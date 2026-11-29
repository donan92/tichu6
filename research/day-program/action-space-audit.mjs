import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';
import { act, botAction, legalPlays, partners, team } from '../../src/game.js';
import { simulatePair } from './simulation.mjs';
import { neuralPolicy } from './neural-policy.js';

/** Inspect the current chooser boundary, not all legal game actions or optimal play. */
export function inspectChoiceBoundary(state, seat, action, options = {}) {
  if (state.phase !== 'play' || state.dogPending != null) return null;
  const hand = state.hands[seat];
  const desired = state.wish ? legalPlays(hand, state.top, state.wish) : [];
  const legal = desired.length ? desired : legalPlays(hand, state.top);
  let offered = null;
  botAction(state, seat, {
    ...options,
    chooseOption: (_hand, _shapes, choices) => {
      offered = choices;
      return choices[0];
    },
  });
  let passLegal = false;
  try {
    act(state, seat, { type: 'pass' });
    passLegal = true;
  } catch (error) {
    assert.ok(['error.leadPass', 'error.wishPass'].includes(error.code));
  }
  const key = (ids) => [...ids].sort().join(',');
  const selected = key(action.ids ?? []);
  if (offered && action.type === 'play')
    assert.ok(offered.some((x) => key(x.cards.map((c) => c.id)) === selected));
  const bombs = legal.filter((x) => x.play.bomb).length;
  const offeredBombs = offered?.filter((x) => x.play.bomb).length ?? 0;
  const finishing = legal.some((x) => x.cards.length === hand.length);
  return {
    playDecisions: 1,
    declarations: Number(action.type === 'tichu'),
    chooserInvoked: Number(offered !== null),
    learnedMultipleChoice: Number((offered?.length ?? 0) > 1),
    legalPass: Number(passLegal),
    chooserWithLegalPassOmitted: Number(offered !== null && passLegal),
    passWithLegalCardAlternative: Number(
      action.type === 'pass' && legal.length > 0,
    ),
    teammateLeadPassWithCards: Number(
      action.type === 'pass' &&
        legal.length > 0 &&
        state.last != null &&
        team(state.last) === team(seat),
    ),
    opponentLeadPassWithBomb: Number(
      action.type === 'pass' &&
        bombs > 0 &&
        state.last != null &&
        team(state.last) !== team(seat),
    ),
    chooserWithBombOptionsRemoved: Number(
      offered !== null && offeredBombs < bombs,
    ),
    forcedFinishingPlay: Number(
      offered === null && action.type === 'play' && finishing,
    ),
    finishingBeforeCallingTeammate: Number(
      offered === null &&
        action.type === 'play' &&
        finishing &&
        !state.finish.length &&
        !state.calls[seat] &&
        partners(seat).some((i) => state.calls[i]) &&
        passLegal,
    ),
  };
}

export function auditActionSpace(policy, pairs = 16) {
  assert.ok(Number.isInteger(pairs) && pairs >= 1 && pairs <= 128);
  const scenarios = {};
  for (const declaration of [null, 'small', 'large']) {
    const name = declaration ?? 'natural';
    const counts = {};
    let moves = 0;
    for (let pair = 0; pair < pairs; pair++) {
      const result = simulatePair({
        namespace: `engineering-choice-boundary-20261129:${name}`,
        pair,
        declaration,
        fastHistory: true,
        actionForCandidate(state, seat, options) {
          const action = policy(state, seat, options);
          const sample = inspectChoiceBoundary(state, seat, action, options);
          if (sample)
            for (const [key, value] of Object.entries(sample))
              counts[key] = (counts[key] ?? 0) + value;
          return action;
        },
      });
      moves += result.results.reduce((sum, x) => sum + x.moves, 0);
    }
    scenarios[name] = {
      mirroredRoundPairs: pairs,
      rounds: pairs * 2,
      moves,
      counts,
    };
  }
  return {
    purpose:
      'Engineering coverage diagnostic; no claim that omitted actions are better',
    scenarios,
    limits: [
      'Counts cover candidate-team on-turn play decisions, not all six actors or full matches',
      'Pass legality is checked by the authoritative engine; card alternatives use its legalPlays enumerator',
      'Off-turn bomb interrupts, exchange, declaration choice, wish and recipient selection are outside this audit',
      'Forced declaration rounds are shifted stress cases, not human calling frequencies',
    ],
  };
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
) {
  const modelBytes = readFileSync(process.argv[2]);
  const parameters = JSON.parse(readFileSync(process.argv[3])).parameters;
  const report = auditActionSpace(
    neuralPolicy(JSON.parse(modelBytes), parameters, 10),
  );
  report.policy = {
    modelSHA256: createHash('sha256').update(modelBytes).digest('hex'),
    threshold: 10,
  };
  writeFileSync(process.argv[4], JSON.stringify(report, null, 2) + '\n', {
    flag: 'wx',
  });
  console.log(JSON.stringify(report));
}
