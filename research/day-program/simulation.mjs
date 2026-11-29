import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import {
  act,
  botAction,
  deck,
  newGame,
  startRound,
  team,
} from '../../src/game.js';
import { declarationDeal } from '../bots/verify-declarations.mjs';
import { createChooser } from './policy.js';
import { simulationAct } from './simulation-act.js';

export function simulatePair({
  namespace,
  pair,
  parameters,
  mode = 'round',
  scenario = 'team',
  actionForCandidate,
  actionForOpponent,
  fastHistory = false,
  declaration = null,
  startStateForTeam,
  trackCalls = false,
}) {
  assert.ok(typeof namespace === 'string' && namespace.length <= 200);
  assert.ok(Number.isSafeInteger(pair) && pair >= 0);
  assert.ok(['round', 'match'].includes(mode));
  assert.ok(['team', 'mixed', 'duo'].includes(scenario));
  assert.equal(typeof trackCalls, 'boolean');
  assert.ok(declaration === null || ['small', 'large'].includes(declaration));
  assert.ok(
    !declaration || mode === 'round',
    'Declaration stress is a round diagnostic',
  );
  const caller = pair % 6;
  const chooser = actionForCandidate ? null : createChooser(parameters),
    results = [];
  const step = fastHistory ? simulationAct : act;
  for (const candidateTeam of [0, 1]) {
    const callStats = Object.fromEntries(
      ['candidate', 'teammate', 'opponent'].map((role) => [
        role,
        Object.fromEntries(
          ['small', 'large'].map((kind) => [
            kind,
            { count: 0, successful: 0, points: 0 },
          ]),
        ),
      ]),
    );
    const isCandidate = (seat) =>
      team(seat) === candidateTeam &&
      (scenario === 'team' ||
        (scenario === 'mixed'
          ? seat === candidateTeam + 2 * (pair % 3)
          : seat !== candidateTeam + 2 * (pair % 3)));
    let state = startStateForTeam
        ? startStateForTeam(candidateTeam)
        : newGame(),
      moves = 0;
    const trace = createHash('sha256');
    do {
      assert.ok(state.round < 80, 'Match exceeded 80 rounds');
      state = startRound(
        state,
        declarationDeal(deck(), namespace, pair, state.round + 1),
      );
      let roundMoves = 0;
      while (!['roundEnd', 'matchEnd'].includes(state.phase)) {
        assert.ok(++roundMoves <= 2000, 'Round exceeded 2,000 actions');
        const forceSmall =
          declaration === 'small' &&
          state.phase === 'exchange' &&
          !state.calls[caller];
        const seat = forceSmall
          ? caller
          : state.phase === 'grand'
            ? state.ready.findIndex((ready) => !ready)
            : state.phase === 'exchange'
              ? state.exchanges.findIndex((exchange) => !exchange)
              : state.phase === 'trick'
                ? state.last
                : state.turn;
        const candidate = isCandidate(seat);
        const policyOptions = { allowDeclarations: !declaration };
        const action =
          declaration && state.phase === 'grand'
            ? {
                type: 'grand',
                call: declaration === 'large' && seat === caller,
              }
            : forceSmall
              ? { type: 'tichu' }
              : candidate && actionForCandidate
                ? actionForCandidate(state, seat, policyOptions)
                : team(seat) !== candidateTeam && actionForOpponent
                  ? actionForOpponent(state, seat, policyOptions)
                  : botAction(state, seat, {
                      ...policyOptions,
                      ...(candidate ? { chooseOption: chooser } : {}),
                    });
        if (declaration && !forceSmall)
          assert.notEqual(
            action.type,
            'tichu',
            'Stress policy ignored disabled extra declarations',
          );
        trace.update(
          JSON.stringify({ round: state.round, seat, action }) + '\n',
        );
        state = step(state, seat, action);
      }
      moves += roundMoves;
      if (trackCalls)
        for (const [seat, value] of state.calls.entries()) {
          if (!value) continue;
          assert.ok([100, 200].includes(value));
          const role = isCandidate(seat)
            ? 'candidate'
            : team(seat) === candidateTeam
              ? 'teammate'
              : 'opponent';
          const stats = callStats[role][value === 100 ? 'small' : 'large'];
          const success = state.finish[0] === seat;
          stats.count++;
          stats.successful += Number(success);
          stats.points += success ? value : -value;
        }
    } while (mode === 'match' && state.phase !== 'matchEnd');
    if (declaration) {
      assert.equal(state.calls.filter(Boolean).length, 1);
      assert.equal(state.calls[caller], declaration === 'large' ? 200 : 100);
    }
    const margin =
      state.scores[candidateTeam] - state.scores[1 - candidateTeam];
    if (mode === 'match') assert.notEqual(margin, 0);
    results.push({
      margin,
      win: margin > 0 ? 1 : margin < 0 ? 0 : 0.5,
      rounds: state.round,
      moves,
      traceSHA256: trace.digest('hex'),
      ...(trackCalls ? { calls: callStats } : {}),
      ...(startStateForTeam
        ? {
            roundMargin:
              state.delta[candidateTeam] - state.delta[1 - candidateTeam],
          }
        : {}),
      ...(declaration
        ? {
            declaration: {
              kind: declaration,
              seat: caller,
              callerOnCandidateTeam: team(caller) === candidateTeam,
              successful: state.finish[0] === caller,
            },
          }
        : {}),
    });
  }
  return { pair, results };
}
