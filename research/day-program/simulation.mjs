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
}) {
  assert.ok(typeof namespace === 'string' && namespace.length <= 200);
  assert.ok(Number.isSafeInteger(pair) && pair >= 0);
  assert.ok(['round', 'match'].includes(mode));
  assert.ok(['team', 'mixed', 'duo'].includes(scenario));
  const chooser = actionForCandidate ? null : createChooser(parameters),
    results = [];
  const step = fastHistory ? simulationAct : act;
  for (const candidateTeam of [0, 1]) {
    let state = newGame(),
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
        const seat =
          state.phase === 'grand'
            ? state.ready.findIndex((ready) => !ready)
            : state.phase === 'exchange'
              ? state.exchanges.findIndex((exchange) => !exchange)
              : state.phase === 'trick'
                ? state.last
                : state.turn;
        const candidate =
          team(seat) === candidateTeam &&
          (scenario === 'team' ||
            (scenario === 'mixed'
              ? seat === candidateTeam + 2 * (pair % 3)
              : seat !== candidateTeam + 2 * (pair % 3)));
        const action =
          candidate && actionForCandidate
            ? actionForCandidate(state, seat)
            : team(seat) !== candidateTeam && actionForOpponent
              ? actionForOpponent(state, seat)
              : botAction(
                  state,
                  seat,
                  candidate ? { chooseOption: chooser } : {},
                );
        trace.update(
          JSON.stringify({ round: state.round, seat, action }) + '\n',
        );
        state = step(state, seat, action);
      }
      moves += roundMoves;
    } while (mode === 'match' && state.phase !== 'matchEnd');
    const margin =
      state.scores[candidateTeam] - state.scores[1 - candidateTeam];
    if (mode === 'match') assert.notEqual(margin, 0);
    results.push({
      margin,
      win: margin > 0 ? 1 : margin < 0 ? 0 : 0.5,
      rounds: state.round,
      moves,
      traceSHA256: trace.digest('hex'),
    });
  }
  return { pair, results };
}
