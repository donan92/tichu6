import test from 'node:test';
import assert from 'node:assert/strict';
import { act, botAction, deck, newGame, startRound } from '../src/game.js';
import { declarationDeal } from '../research/bots/verify-declarations.mjs';
import { BASELINE } from '../research/day-program/policy.js';
import { simulationAct } from '../research/day-program/simulation-act.js';
import {
  generateChoices,
  nextSeat,
} from '../research/day-program/choice-data.mjs';
import { simulatePair } from '../research/day-program/simulation.mjs';

function withoutArchive(state) {
  const copy = { ...state };
  delete copy.trickHistory;
  return copy;
}

test('research archive pruning preserves every authoritative transition over several rounds', () => {
  let full = newGame(),
    fast = newGame(),
    count = 0;
  for (let round = 1; round <= 3; round++) {
    const cards = declarationDeal(deck(), 'unit-archive-transition', 0, round);
    full = startRound(full, cards);
    fast = startRound(fast, cards);
    while (!['roundEnd', 'matchEnd'].includes(full.phase)) {
      const seat = nextSeat(full),
        action = botAction(full, seat);
      assert.deepEqual(botAction(fast, seat), action);
      const before = structuredClone(fast);
      full = act(full, seat, action);
      const after = simulationAct(fast, seat, action);
      assert.deepEqual(
        fast,
        before,
        'The optimization cannot mutate an input snapshot',
      );
      fast = after;
      assert.deepEqual(withoutArchive(fast), withoutArchive(full));
      assert.ok(++count < 6000);
    }
    if (full.phase === 'matchEnd') break;
  }
  assert.ok(count > 100);
});

test('counterfactual rows, alternative actions and outcomes stay identical after archive pruning', () => {
  const task = {
    namespace: 'unit-choice-archive',
    game: 112,
    parameters: BASELINE,
  };
  assert.deepEqual(
    generateChoices({ ...task, fastHistory: true }),
    generateChoices(task),
  );
});

test('complete mirrored match trajectories and settlement do not change', () => {
  const task = {
    namespace: 'unit-match-archive',
    pair: 12,
    parameters: BASELINE,
    mode: 'match',
  };
  assert.deepEqual(
    simulatePair({ ...task, fastHistory: true }),
    simulatePair(task),
  );
});
