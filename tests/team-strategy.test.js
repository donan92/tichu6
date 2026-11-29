import test from 'node:test';
import assert from 'node:assert/strict';
import {
  deck,
  newGame,
  startRound,
  classify,
  beats,
  act,
} from '../src/game.js';
import {
  handPlan,
  exchangeForTeam,
  teamStrategy,
} from '../research/strategy/policy.mjs';
function cards(ranks) {
  const pool = deck();
  return ranks.map((rank) => {
    const i = pool.findIndex((c) =>
      typeof rank === 'string'
        ? c.special === rank
        : !c.special && c.rank === rank,
    );
    return pool.splice(i, 1)[0];
  });
}
function state(hand) {
  const s = startRound(newGame(), deck());
  s.phase = 'play';
  s.turn = 0;
  s.hands[0] = cards(hand);
  return s;
}
function response(hand, power = 13) {
  const s = state(hand);
  s.top = { kind: 'single', size: 1, power, bomb: 0, cards: cards([13]) };
  s.last = 1;
  s.pile = cards([13]);
  return s;
}

test('team exchange prefers usable isolated middling cards over dog, mahjong and weak lows', () => {
  const s = state(['dog', 'mahjong', 2, 8, 10, 6, 6, 14, 14]);
  s.phase = 'exchange';
  const action = exchangeForTeam(s, 0);
  const ranks = action.ids.map(
    (id) => s.hands[0].find((c) => c.id === id).rank,
  );
  assert.deepEqual(
    ranks.sort((a, b) => a - b),
    [8, 10],
  );
  s.calls[2] = 200;
  assert.equal(
    s.hands[0].find((c) => c.id === exchangeForTeam(s, 0).ids[0]).rank,
    14,
  );
});
test('partition planning preserves a straight and identifies a one-turn hand', () => {
  const s = state([3, 4, 5, 6, 7, 14]);
  s.hands[0][1] = deck().find((c) => c.rank === 4 && c.suit === 1);
  const plan = handPlan(s.hands[0]);
  assert.equal(plan.turns(plan.all), 2);
  const a = teamStrategy(s, 0);
  assert.equal(a.ids.length, 5);
  assert.equal(
    classify(a.ids.map((id) => s.hands[0].find((c) => c.id === id))).kind,
    'straight',
  );
});
test('aces are not discarded as low full-house kickers except when finishing', () => {
  const s = state([2, 2, 2, 14, 14, 4, 5]);
  const a = teamStrategy(s, 0);
  const p = classify(a.ids.map((id) => s.hands[0].find((c) => c.id === id)));
  assert.notEqual(p.kind, 'fullhouse');
  const finish = state([2, 2, 2, 14, 14]);
  assert.equal(teamStrategy(finish, 0).ids.length, 5);
});
test('K plus Phoenix is beatable by A and normally avoided, with legal urgent/finish exceptions', () => {
  const s = response(['phoenix', 2, 3]);
  const phoenix = classify(cards(['phoenix']), s.top);
  assert.equal(phoenix.power, 13.5);
  assert.ok(beats(classify(cards([14])), phoenix));
  assert.equal(teamStrategy(s, 0).type, 'pass');
  s.hands[1] = cards([2]);
  assert.equal(teamStrategy(s, 0).type, 'play');
  assert.equal(teamStrategy(response(['phoenix']), 0).type, 'play');
});
test('team control is protected and wishes still override passing', () => {
  const s = response([14, 5, 6]);
  s.last = 2;
  assert.equal(teamStrategy(s, 0).type, 'pass');
  s.wish = 14;
  const a = teamStrategy(s, 0);
  assert.equal(a.type, 'play');
  assert.equal(s.hands[0].find((c) => c.id === a.ids[0]).rank, 14);
  assert.doesNotThrow(() => act(s, 0, a));
});
test('policy does not inspect hidden opponent/partner identities', () => {
  const s = response([14, 'phoenix', 3, 3, 5, 6, 7]);
  const before = teamStrategy(s, 0);
  for (let seat = 1; seat < 6; seat++)
    s.hands[seat] = s.hands[seat].map(
      () =>
        new Proxy(
          {},
          {
            get() {
              throw Error('Hidden identity accessed');
            },
          },
        ),
    );
  assert.deepEqual(teamStrategy(s, 0), before);
});
