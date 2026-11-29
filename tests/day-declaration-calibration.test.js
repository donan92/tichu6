import test from 'node:test';
import assert from 'node:assert/strict';
import { botAction, deck, newGame, startRound, act } from '../src/game.js';
import { calibratedPolicy } from '../research/day-program/declaration-policy.js';
import { simulatePair } from '../research/day-program/simulation.mjs';
import { BASELINE } from '../research/day-program/policy.js';

const original = { large: 5.5, small: 7 };
const request = {
  namespace: 'unit-natural-declaration-calibration',
  parameters: BASELINE,
  mode: 'match',
  fastHistory: true,
};

test('original calibration preserves complete traces in each teammate configuration', () => {
  const policy = calibratedPolicy(botAction, original);
  for (const scenario of ['team', 'mixed', 'duo'])
    for (let pair = 0; pair < 2; pair++) {
      const options = { ...request, scenario, pair };
      assert.deepEqual(
        simulatePair({ ...options, actionForCandidate: policy }),
        simulatePair(options),
      );
    }
});

test('Large threshold changes only the permitted visible-ten decision', () => {
  const cards = deck();
  const ten = [
    ...[14, 2, 4, 6].flatMap((rank) =>
      cards.filter((card) => !card.special && card.rank === rank).slice(0, 2),
    ),
    ...cards.filter((card) => ['dragon', 'phoenix'].includes(card.special)),
  ];
  const selected = new Set(ten.map((card) => card.id));
  const state = startRound(newGame(), [
    ...ten,
    ...cards.filter((card) => !selected.has(card.id)),
  ]);
  const low = calibratedPolicy(botAction, { large: 3.5, small: 7 });
  const high = calibratedPolicy(botAction, original);
  assert.deepEqual(low(state, 0), { type: 'grand', call: true });
  assert.deepEqual(high(state, 0), { type: 'grand', call: false });
  assert.equal(act(state, 0, low(state, 0)).calls[0], 200);
  const guarded = structuredClone(state);
  guarded.hands = guarded.hands.map((hand, seat) =>
    seat
      ? new Proxy(hand, {
          get() {
            assert.fail('Other hand accessed');
          },
        })
      : hand.map((card) =>
          selected.has(card.id)
            ? card
            : new Proxy(card, {
                get(target, key) {
                  assert.equal(key, 'id', 'Hidden-eight face accessed');
                  return target.id;
                },
              }),
        ),
  );
  assert.deepEqual(low(guarded, 0), { type: 'grand', call: true });
  assert.deepEqual(low(state, 0, { allowDeclarations: false }), {
    type: 'grand',
    call: false,
  });
});

test('late/duplicate/dog/disabled declaration guards delegate without inspecting cards', () => {
  let calls = 0;
  const fallback = (_state, _seat, options) => {
    assert.equal(options.allowDeclarations, false);
    calls++;
    return { type: 'pass' };
  };
  const policy = calibratedPolicy(fallback, { large: 0, small: 0 });
  const state = startRound(newGame(), deck());
  for (const change of [
    { calls: [100, 0, 0, 0, 0, 0] },
    { played: [true, false, false, false, false, false] },
    { finish: [1] },
    { dogPending: 0 },
    { phase: 'exchange' },
    { ready: [true, false, false, false, false, false] },
  ]) {
    const guarded = { ...state, ...change };
    Object.defineProperty(guarded, 'hands', {
      get() {
        return assert.fail('Hand accessed');
      },
    });
    assert.deepEqual(policy(guarded, 0), { type: 'pass' });
  }
  assert.deepEqual(policy(null, 0, { allowDeclarations: false }), {
    type: 'pass',
  });
  assert.equal(calls, 7);
  for (const invalid of [
    null,
    {},
    { large: 5 },
    { ...original, extra: 1 },
    { large: NaN, small: 7 },
    { large: -1, small: 7 },
    { large: 21, small: 7 },
  ])
    assert.throws(() => calibratedPolicy(fallback, invalid), /Invalid/);
});

test('Small calibration preserves immediate finishes, table legality and teammate caution', () => {
  const cards = deck();
  const paired = Array.from({ length: 9 }, (_, index) =>
    cards.filter(
      (card) =>
        card.rank === index + 2 &&
        card.id.startsWith('0-') &&
        [index % 4, (index + 1) % 4].includes(card.suit),
    ),
  ).flat();
  const stateFor = (hand) => {
    const ids = new Set(hand.map((card) => card.id));
    const state = startRound(newGame(), [
      ...hand,
      ...cards.filter((card) => !ids.has(card.id)),
    ]);
    state.phase = 'play';
    state.turn = 0;
    return state;
  };
  const policy = calibratedPolicy(botAction, { large: 20, small: 20 });
  const state = stateFor(paired);
  assert.equal(policy(state, 0).type, 'tichu');
  assert.equal(act(state, 0, policy(state, 0)).calls[0], 100);
  state.top = { kind: 'pairs', size: 18, power: 11, bomb: 0 };
  state.last = 1;
  assert.deepEqual(policy(state, 0), { type: 'pass' });
  const almost = stateFor([
    ...paired.slice(0, 16),
    ...cards.filter((card) => ['dragon', 'phoenix'].includes(card.special)),
  ]);
  assert.equal(policy(almost, 0).type, 'tichu');
  almost.calls[2] = 100;
  assert.notEqual(policy(almost, 0).type, 'tichu');
  assert.deepEqual(policy(almost, 0), botAction(almost, 0));
});

test('call tracking is observational and accounts for legal caller roles and points', () => {
  for (const scenario of ['team', 'mixed', 'duo'])
    for (const declaration of ['small', 'large'])
      for (let pair = 0; pair < 6; pair++) {
        const options = {
          ...request,
          mode: 'round',
          pair,
          scenario,
          declaration,
        };
        const originalResult = simulatePair(options);
        const tracked = simulatePair({ ...options, trackCalls: true });
        for (const [index, result] of tracked.results.entries()) {
          const { calls, ...rest } = result;
          assert.deepEqual(rest, originalResult.results[index]);
          const caller = pair % 6;
          const candidate =
            result.declaration.callerOnCandidateTeam &&
            (scenario === 'team' ||
              (scenario === 'mixed'
                ? caller === index + 2 * (pair % 3)
                : caller !== index + 2 * (pair % 3)));
          const role = candidate
            ? 'candidate'
            : result.declaration.callerOnCandidateTeam
              ? 'teammate'
              : 'opponent';
          const count = calls[role][declaration];
          assert.equal(count.count, 1);
          assert.equal(count.successful, Number(result.declaration.successful));
          assert.equal(
            count.points,
            (declaration === 'small' ? 100 : 200) * (count.successful ? 1 : -1),
          );
          assert.equal(
            Object.values(calls)
              .flatMap(Object.values)
              .reduce((sum, entry) => sum + entry.count, 0),
            1,
          );
        }
      }
});
