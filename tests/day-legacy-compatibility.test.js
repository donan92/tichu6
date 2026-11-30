import test from 'node:test';
import assert from 'node:assert/strict';
import {
  deck,
  newGame,
  partners,
  recipientSeats,
  startRound,
} from '../src/game.js';
import { botAction as frozenAction } from '../research/bots/baseline.js';
import { legacyCompatibleAction } from '../research/bots/legacy-compatible.js';
import { simulatePair } from '../research/day-program/simulation.mjs';
import { BASELINE } from '../research/day-program/policy.js';

test('legacy recipient adapter changes only an illegal Dog or Dragon target', () => {
  const cards = deck();
  for (let seat = 0; seat < 6; seat++) {
    for (const kind of ['dog', 'dragon']) {
      for (const finished of [false, true, 'all']) {
        const state = startRound(newGame(), cards);
        state.phase = kind === 'dog' ? 'play' : 'trick';
        state.turn = seat;
        state.last = seat;
        state.hands = Array.from({ length: 6 }, (_, i) => [cards[i]]);
        const potential =
          kind === 'dog'
            ? partners(seat)
            : [1, 3, 5].map((n) => (seat + n) % 6);
        if (finished) state.hands[potential[0]] = [];
        if (finished === 'all') for (const i of potential) state.hands[i] = [];
        if (kind === 'dog')
          state.hands[seat] = [cards.find((c) => c.special === 'dog')];
        else state.top = { cards: [cards.find((c) => c.special === 'dragon')] };
        const before = structuredClone(state);
        const original = frozenAction(state, seat);
        const actual = legacyCompatibleAction(state, seat);
        const valid = recipientSeats(state, seat, kind);
        assert.deepEqual(actual, {
          ...original,
          target: valid.includes(original.target) ? original.target : valid[0],
        });
        assert.deepEqual(state, before);
      }
    }
    const state = startRound(newGame(), cards);
    assert.deepEqual(
      legacyCompatibleAction(state, seat),
      frozenAction(state, seat),
    );
  }
});

test('adapted legacy completes current-rule mirrored matches', () => {
  for (let pair = 0; pair < 12; pair++) {
    const result = simulatePair({
      namespace: 'unit-legacy-recipient-compatibility',
      pair,
      parameters: BASELINE,
      mode: 'match',
      fastHistory: true,
      actionForOpponent: legacyCompatibleAction,
    });
    assert.equal(result.results.length, 2);
    for (const game of result.results)
      assert.ok(game.rounds > 0 && game.moves > 0);
  }
});
