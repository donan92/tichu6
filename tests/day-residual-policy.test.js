import test from 'node:test';
import assert from 'node:assert/strict';
import { act, botAction } from '../src/game.js';
import { simulatePair } from '../research/day-program/simulation.mjs';
import { residualChooser } from '../research/day-program/residual-policy.mjs';

test('high residual threshold preserves full matches and disabled declaration permission', () => {
  const policy = residualChooser(
    botAction,
    () => 0,
    () => 0,
    40,
  );
  for (const declaration of [null, 'small', 'large']) {
    const input = {
      namespace: 'unit-residual-default',
      pair: 0,
      mode: declaration ? 'round' : 'match',
      declaration,
      fastHistory: true,
    };
    assert.deepEqual(
      simulatePair({ ...input, actionForCandidate: policy }),
      simulatePair({ ...input, actionForCandidate: botAction }),
    );
  }
  assert.throws(() =>
    residualChooser(
      botAction,
      () => 0,
      () => 0,
      -1,
    ),
  );
});

test('residual overrides expose legal pass and card choices without reading hidden hand contents', () => {
  let changedToPass = 0,
    changedToCards = 0;
  for (const sign of [1, -1]) {
    const policy = residualChooser(
      botAction,
      () => 0,
      (row) => sign * row[252] * 1000,
      20,
    );
    simulatePair({
      namespace: 'unit-residual-alternatives',
      pair: 2,
      fastHistory: true,
      actionForCandidate(state, seat, options) {
        const before = structuredClone(state),
          base = botAction(state, seat, options),
          action = policy(state, seat, options);
        if (base.type !== action.type) {
          if (action.type === 'pass') changedToPass++;
          if (action.type === 'play') changedToCards++;
        }
        assert.doesNotThrow(() => act(state, seat, action));
        const hidden = structuredClone(state);
        hidden.hands = hidden.hands.map((hand, i) =>
          i === seat
            ? hand
            : hand.map((card) => ({ ...card, rank: 2, suit: 0 })),
        );
        assert.deepEqual(policy(hidden, seat, options), action);
        assert.deepEqual(state, before);
        return action;
      },
    });
  }
  assert.ok(changedToPass > 0 && changedToCards > 0);
});
