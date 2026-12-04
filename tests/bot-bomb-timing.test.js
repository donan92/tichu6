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

const all = deck();
const rank = (r, n = 1) =>
  all.filter((c) => !c.special && c.rank === r).slice(0, n);
const special = (name) => all.find((c) => c.special === name);
const scattered = () => [
  ...rank(10, 4),
  ...rank(2, 3),
  ...rank(7, 2),
  ...rank(9),
  ...rank(11),
];
function state(hand, topCards = rank(13), last = 1) {
  const s = startRound(newGame(), all);
  const used = new Set([...hand, ...topCards].map((c) => c.id));
  const rest = all.filter((c) => !used.has(c.id));
  s.phase = 'play';
  s.hands = [
    hand,
    ...Array.from({ length: 5 }, (_, i) => rest.slice(i * 10, i * 10 + 10)),
  ];
  s.turn = 0;
  s.last = last;
  s.top = { ...classify(topCards), cards: topCards };
  s.pile = [...topCards];
  return s;
}
const chosen = (s) => {
  const action = botAction(s, 0);
  return {
    action,
    play:
      action.type === 'play'
        ? classify(
            s.hands[0].filter((c) => action.ids.includes(c.id)),
            s.top,
          )
        : null,
  };
};

test('does not bomb an enemy K before a calling partner can respond', () => {
  const s = state(scattered());
  s.calls[2] = 100;
  assert.equal(chosen(s).action.type, 'pass');
  // Points alone do not override the calling partner opportunity.
  s.pile.push(...rank(5, 3));
  assert.equal(chosen(s).action.type, 'pass');
});

test('does not interrupt a teammate with a bomb, even with an urgent opponent', () => {
  const s = state(scattered(), rank(13), 2);
  s.hands[1] = s.hands[1].slice(0, 1);
  assert.equal(chosen(s).action.type, 'pass');
  assert.equal(
    chosen(state(scattered(), [special('dragon')], 2)).action.type,
    'pass',
  );
});

test('can stop an imminent opponent without requiring a scoring pile', () => {
  const s = state(scattered(), rank(12));
  s.hands[1] = s.hands[1].slice(0, 2);
  assert.equal(chosen(s).play.bomb, 1);
});

test('uses a bomb with a concrete next-lead full-house exit and then finishes it intact', () => {
  let s = state([...rank(10, 4), ...rank(2, 3), ...rank(7, 2)]);
  const { action, play } = chosen(s);
  assert.equal(play.bomb, 1);
  s = act(s, 0, action);
  while (s.phase === 'play') s = act(s, s.turn, { type: 'pass' });
  s = act(s, s.last, { type: 'collect', target: 1 });
  const next = chosen(s);
  assert.equal(next.play.kind, 'fullhouse');
  assert.equal(next.action.ids.length, s.hands[0].length);
  s = act(s, 0, next.action);
  assert.equal(s.hands[0].length, 0);
  assert.equal(s.finish[0], 0);
});

test('finishing and mandatory wishes override bomb conservation', () => {
  const finishing = state(rank(10, 4), rank(13), 2);
  assert.equal(chosen(finishing).action.ids.length, 4);
  const wished = state(scattered(), rank(12));
  wished.wish = 10;
  const next = chosen(wished);
  assert.equal(next.play.bomb, 1);
  assert.doesNotThrow(() => act(wished, 0, next.action));
});

test('preserves rank and straight-flush bombs and uses ordinary responses when available', () => {
  const s = state([...scattered(), ...rank(14)]);
  const move = chosen(s);
  assert.equal(move.play.bomb, 0);
  assert.equal(move.play.power, 14);
  const flush = [2, 3, 4, 5, 6].map((r) =>
    all.find((c) => c.rank === r && c.suit === 0),
  );
  const pending = state([...flush, ...rank(9), ...rank(11)]);
  pending.calls[2] = 100;
  assert.equal(chosen(pending).action.type, 'pass');
});

test('bomb decisions use own cards and public counts without hidden card identities', () => {
  const s = state(scattered());
  s.calls[2] = 100;
  const expected = botAction(s, 0);
  for (let i = 1; i < 6; i++)
    s.hands[i] = new Proxy(s.hands[i], {
      get(target, key) {
        if (key !== 'length') throw Error('Hidden hand access');
        return target.length;
      },
    });
  assert.deepEqual(botAction(s, 0), expected);
});

test('a pending teammate caller gets to respond even when the bot has played before', () => {
  const s = state(scattered());
  s.played[0] = true;
  s.calls[2] = 100;
  assert.equal(chosen(s).action.type, 'pass');
  s.passed = [2];
  assert.equal(chosen(s).play.bomb, 1);
});

test('retains ordinary bomb timing after both partners decline', () => {
  const late = state(scattered());
  late.hands[1] = late.hands[1].slice(0, 6);
  assert.equal(chosen(late).play.bomb, 1);
  const declined = state(scattered());
  declined.calls[2] = 100;
  declined.calls[4] = 200;
  declined.passed = [2, 4];
  assert.equal(chosen(declined).play.bomb, 1);
});

test('a caller whose first-out opportunity has ended does not block late control', () => {
  const s = state(scattered());
  s.calls[2] = 100;
  s.finish = [1];
  s.hands[1] = [];
  assert.equal(chosen(s).play.bomb, 1);
});

test('a bomb interrupts pending trick collection and reopens play', () => {
  const s = state(rank(10, 4), rank(13));
  s.phase = 'trick';
  s.passed = [0, 2, 3, 4, 5];
  const result = act(s, 0, { type: 'play', ids: s.hands[0].map((c) => c.id) });
  assert.equal(result.phase, 'play');
  assert.equal(result.top.bomb, 1);
  assert.equal(result.last, 0);
  assert.deepEqual(result.passed, []);
  assert.equal(s.phase, 'trick');
});
