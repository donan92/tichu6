import test from 'node:test';
import assert from 'node:assert/strict';
import { act, botAction, legalPlays, team } from '../src/game.js';
import { BASELINE, createChooser } from '../research/day-program/policy.js';
import {
  generateChoices,
  nextSeat,
} from '../research/day-program/choice-data.mjs';
import {
  FEATURE_COUNT,
  featureBuilder,
} from '../research/day-program/neural-features.js';

const request = {
  namespace: 'unit-choice-data',
  game: 0,
  parameters: BASELINE,
  audit: true,
};
let fixture;
const data = () => (fixture ??= generateChoices(request));

test('counterfactual choices are deterministic, group-bounded and actual-engine legal', () => {
  const result = data();
  assert.deepEqual(generateChoices(request), result);
  assert.ok(result.samples.length >= 1 && result.samples.length <= 8);
  for (const sample of result.samples) {
    assert.ok(sample.rows.length >= 2 && sample.rows.length <= 4);
    assert.equal(
      new Set(sample.actions.map((action) => JSON.stringify(action.ids))).size,
      sample.rows.length,
    );
    for (let index = 0; index < sample.actions.length; index++) {
      let state = act(sample.state, sample.seat, sample.actions[index]);
      while (!['roundEnd', 'matchEnd'].includes(state.phase)) {
        const seat = nextSeat(state);
        state = act(state, seat, botAction(state, seat));
      }
      assert.equal(
        sample.outcomes[index].margin,
        state.delta[team(sample.seat)] - state.delta[1 - team(sample.seat)],
      );
      assert.equal(sample.rows[index].length, FEATURE_COUNT);
      assert.ok(sample.rows[index].every(Number.isFinite));
    }
  }
});

test('neural features cannot read hidden hands, other exchange IDs, first deals or credentials', () => {
  const sample = data().samples[0],
    state = structuredClone(sample.state);
  const shapes = legalPlays(state.hands[sample.seat]);
  const option = shapes.find(
    (shape) =>
      shape.cards.map((c) => c.id).join() === sample.actions[0].ids.join(),
  );
  assert.ok(option);
  const expected = featureBuilder(state, sample.seat, shapes)(option);
  const denied = () => {
    throw Error('Private information accessed');
  };
  for (let seat = 0; seat < 6; seat++)
    if (seat !== sample.seat) {
      state.hands[seat] = new Proxy(
        { length: state.hands[seat].length },
        { get: (object, key) => (key === 'length' ? object.length : denied()) },
      );
      Object.defineProperty(state.exchanges, seat, { get: denied });
    }
  for (const field of [
    'first',
    'names',
    'log',
    'trickHistory',
    'identityHash',
    'token',
  ])
    Object.defineProperty(state, field, { get: denied });
  assert.deepEqual(
    featureBuilder(state, sample.seat, shapes)(option),
    expected,
  );
  assert.equal(
    createChooser(BASELINE)(state.hands[sample.seat], shapes, [option], {}),
    option,
  );
});

test('choice data includes actual later-round score contexts and shared team calls', () => {
  const result = generateChoices({ ...request, game: 16 });
  assert.ok(result.samples.length);
  assert.ok(result.samples.every((sample) => sample.round === 2));
  assert.ok(result.prefixMoves > 0);
  const sample = data().samples[0];
  const state = structuredClone(sample.state),
    shapes = legalPlays(state.hands[sample.seat]);
  const option = shapes[0],
    before = featureBuilder(state, sample.seat, shapes)(option);
  state.calls[(sample.seat + 2) % 6] = 200;
  assert.notDeepEqual(
    featureBuilder(state, sample.seat, shapes)(option),
    before,
  );
  assert.throws(() =>
    featureBuilder({ ...state, phase: 'grand' }, sample.seat, shapes),
  );
});

test('state-aware continuation choices are captured and replayed without changing mixtures', () => {
  const chooserFactory = (state, seat) => (hand, shapes, options) => {
    assert.equal(hand, state.hands[seat]);
    return options.toSorted((a, b) => b.cards.length - a.cards.length)[0];
  };
  for (const game of [1, 6, 11, 17]) {
    const input = { ...request, game, chooserFactory };
    const result = generateChoices(input);
    const comparable = (data) =>
      JSON.parse(
        JSON.stringify(data, (key, value) =>
          key === 'trickHistory' ? undefined : value,
        ),
      );
    assert.deepEqual(
      comparable(generateChoices({ ...input, fastHistory: true })),
      comparable(result),
    );
    const chooseFor = (state, seat) => {
      const mixture = game % 4,
        side = Math.floor(game / 4) % 2;
      return mixture === 1 ||
        (team(seat) === side &&
          (mixture === 2 || seat === side + 2 * (Math.floor(game / 8) % 3)))
        ? chooserFactory(state, seat)
        : undefined;
    };
    for (const sample of result.samples) {
      const fallback = botAction(sample.state, sample.seat);
      assert.ok(
        sample.actions.some(
          (action) => JSON.stringify(action) === JSON.stringify(fallback),
        ),
        'The deployed compact fallback must be among the paired alternatives',
      );
      assert.deepEqual(
        sample.actions[0],
        botAction(sample.state, sample.seat, {
          chooseOption: chooseFor(sample.state, sample.seat),
        }),
      );
      for (let i = 0; i < sample.actions.length; i++) {
        let state = act(sample.state, sample.seat, sample.actions[i]);
        while (!['roundEnd', 'matchEnd'].includes(state.phase)) {
          const seat = nextSeat(state);
          state = act(
            state,
            seat,
            botAction(state, seat, {
              chooseOption: chooseFor(state, seat),
            }),
          );
        }
        assert.equal(
          sample.outcomes[i].margin,
          state.delta[team(sample.seat)] - state.delta[1 - team(sample.seat)],
        );
      }
    }
  }
  assert.throws(() => generateChoices({ ...request, chooserFactory: {} }));
});
