import test from 'node:test';
import assert from 'node:assert/strict';
import {
  act,
  botAction,
  classify,
  deck,
  newGame,
  startRound,
} from '../src/game.js';
import { dueAction } from '../src/game-clock.ts';

const cards = deck();
const rank = (value, count) =>
  cards.filter((card) => !card.special && card.rank === value).slice(0, count);
const special = (name) => cards.find((card) => card.special === name);
const strongTen = [...rank(14, 8), special('dragon'), special('phoenix')];
const strongHand = [
  ...rank(14, 4),
  ...rank(13, 4),
  ...rank(12, 4),
  ...rank(11, 4),
  special('dragon'),
  special('phoenix'),
];

function dealt(first) {
  const ids = new Set(first.map((card) => card.id));
  return startRound(newGame(), [
    ...first,
    ...cards.filter((card) => !ids.has(card.id)),
  ]);
}
function playing() {
  const state = dealt(strongHand);
  state.phase = 'play';
  state.ready.fill(true);
  state.turn = 0;
  return state;
}

test('large declaration uses only the first ten cards and records the 200-point call', () => {
  const state = dealt(strongTen);
  const action = botAction(state, 0);
  assert.deepEqual(action, { type: 'grand', call: true });
  const next = act(state, 0, action);
  assert.equal(next.calls[0], 200);
  assert.equal(next.ready[0], true);
  assert.equal(next.phase, 'grand');
  assert.ok(next.log.some((entry) => entry.code === 'log.grand'));

  const guarded = structuredClone(state);
  const visible = new Set(guarded.first[0]);
  guarded.hands[0] = guarded.hands[0].map((card) =>
    visible.has(card.id)
      ? card
      : new Proxy(card, {
          get(target, key) {
            if (key !== 'id') throw Error('Undealt card inspected');
            return target.id;
          },
        }),
  );
  for (let seat = 1; seat < 6; seat++)
    guarded.hands[seat] = new Proxy(guarded.hands[seat], {
      get() {
        throw Error('Opponent hand inspected');
      },
    });
  assert.deepEqual(botAction(guarded, 0), action);
});

test('strong hidden cards cannot turn a weak initial ten into a large call', () => {
  const weak = [2, 3, 5, 6, 8, 9, 11, 12, 13].map((value, index) =>
    cards.find((card) => card.rank === value && card.suit === index % 4),
  );
  weak.push(special('dog'));
  const state = dealt([...weak, ...rank(14, 8)]);
  assert.deepEqual(botAction(state, 0), { type: 'grand', call: false });
});

test('small declaration preserves the hand and turn, then resumes play after serialization', () => {
  const state = playing();
  const action = botAction(state, 0);
  assert.deepEqual(action, { type: 'tichu' });
  const declared = act(state, 0, action);
  assert.equal(declared.calls[0], 100);
  assert.equal(declared.turn, 0);
  assert.equal(declared.played[0], false);
  assert.deepEqual(declared.hands, state.hands);
  assert.ok(declared.log.some((entry) => entry.code === 'log.tichu'));
  const restored = JSON.parse(JSON.stringify(declared));
  const play = botAction(restored, 0);
  assert.equal(play.type, 'play');
  const next = act(restored, 0, play);
  assert.equal(next.calls[0], 100);
  assert.equal(next.played[0], true);
  assert.ok(next.hands[0].length < 18);
});

test('small call never repeats, follows a played card or starts after first-out', () => {
  for (const mutate of [
    (state) => {
      state.calls[0] = 100;
    },
    (state) => {
      state.calls[0] = 200;
    },
    (state) => {
      state.played[0] = true;
    },
    (state) => {
      state.finish = [1];
      state.hands[1] = [];
    },
  ]) {
    const state = playing();
    mutate(state);
    assert.notEqual(botAction(state, 0).type, 'tichu');
  }
  const exchanging = playing();
  exchanging.phase = 'exchange';
  assert.equal(botAction(exchanging, 0).type, 'exchange');
});

test('small declaration cannot inspect other hands or mutate its input', () => {
  const state = playing();
  const before = structuredClone(state);
  assert.deepEqual(botAction(state, 0), { type: 'tichu' });
  assert.deepEqual(state, before);
  for (let seat = 1; seat < 6; seat++)
    state.hands[seat] = new Proxy(state.hands[seat], {
      get() {
        throw Error('Opponent hand inspected');
      },
    });
  assert.deepEqual(botAction(state, 0), { type: 'tichu' });
});

test('an immediately playable full hand can call Small without high-card controls', () => {
  const hand = Array.from({ length: 9 }, (_, i) =>
    cards.filter((card) => card.rank === i + 2).slice(0, 2),
  ).flat();
  const state = dealt(hand);
  state.phase = 'play';
  state.ready.fill(true);
  state.turn = 0;
  const action = botAction(state, 0);
  assert.deepEqual(action, { type: 'tichu' });
  const declared = act(state, 0, action);
  const play = botAction(declared, 0);
  assert.equal(play.ids.length, 18);
  const finished = act(declared, 0, play);
  assert.equal(finished.finish[0], 0);
  assert.equal(finished.hands[0].length, 0);
  assert.equal(finished.calls[0], 100);
});

test('human timeout plays a lead or mandatory wish without voluntarily wagering', () => {
  for (const wish of [null, 14]) {
    const state = playing();
    state.deadline = 100;
    if (wish) {
      state.wish = wish;
      const topCards = rank(10, 1);
      state.top = { ...classify(topCards), cards: topCards };
      state.last = 1;
      state.pile = topCards;
    }
    assert.equal(botAction(state, 0).type, 'tichu');
    const due = dueAction(state, 100);
    assert.equal(due.action.type, 'play');
    const next = act(state, due.seat, due.action);
    assert.equal(next.calls[0], 0);
    assert.equal(next.played[0], true);
  }
  assert.deepEqual(
    botAction(dealt(strongTen), 0, { allowDeclarations: false }),
    {
      type: 'grand',
      call: false,
    },
  );
});
