import assert from 'node:assert/strict';
import {
  act,
  deck,
  legalPlays,
  newGame,
  partners,
  startRound,
} from '../../src/game.js';

/** Engineering hands built through real deal/declaration/exchange transitions. */
export function denseChoiceFixtures() {
  const cards = deck(),
    byId = new Map(cards.map((card) => [card.id, card]));
  const range = (lo, hi) =>
    Array.from({ length: hi - lo + 1 }, (_, i) => lo + i);
  const suited = (ranks, suits) =>
    ranks.flatMap((rank) => suits.map((suit) => `0-${suit}-${rank}`));
  const hands = {
    'paired-run': [...suited(range(2, 9), [0, 1]), 'mahjong', 'phoenix'],
    'triple-run': [
      ...suited(range(2, 6), [0, 1, 2]),
      ...suited([7], [0, 1]),
      'mahjong',
    ],
    'four-bombs': [...suited(range(2, 5), [0, 1, 2, 3]), 'mahjong', 'phoenix'],
    'double-eight': [
      ...cards.filter((c) => c.rank === 2 || c.rank === 3).map((c) => c.id),
      'mahjong',
      'phoenix',
    ],
    'same-suit-run': [
      ...suited(range(2, 14), [0]),
      ...range(2, 4).map((rank) => `1-0-${rank}`),
      'mahjong',
      'phoenix',
    ],
    'rainbow-run': [
      ...range(2, 14).map((rank) => `0-${rank % 4}-${rank}`),
      ...range(2, 4).map((rank) => `0-${(rank + 1) % 4}-${rank}`),
      'mahjong',
      'phoenix',
    ],
    'mixed-specials': [
      ...suited(range(8, 14), [0, 1]),
      'mahjong',
      'dog',
      'phoenix',
      'dragon',
    ],
  };
  const fixtures = [];
  for (const [name, ids] of Object.entries(hands)) {
    assert.equal(ids.length, 18);
    assert.equal(new Set(ids).size, 18);
    const selected = ids.map((id) => byId.get(id));
    assert.ok(selected.every(Boolean));
    const rest = cards.filter((card) => !ids.includes(card.id));
    for (let seat = 0; seat < 6; seat++) {
      const finalHands = Array.from({ length: 6 }, (_, i) =>
        i === seat
          ? selected
          : rest.slice(
              (i < seat ? i : i - 1) * 18,
              (i < seat ? i + 1 : i) * 18,
            ),
      );
      // Invert the two required team exchanges so the desired hand is reached
      // legally, without assigning phase, hands, calls, turn or hidden fields.
      const dealt = finalHands.map((hand, i) => [
        ...hand.slice(2),
        finalHands[partners(i)[0]][0],
        finalHands[partners(i)[1]][1],
      ]);
      let state = startRound(newGame(), dealt.flat());
      for (let i = 0; i < 6; i++)
        state = act(state, i, { type: 'grand', call: false });
      for (let i = 0; i < 6; i++)
        state = act(state, i, {
          type: 'exchange',
          ids: [
            finalHands[partners(i)[0]][0].id,
            finalHands[partners(i)[1]][1].id,
          ],
        });
      assert.equal(state.phase, 'play');
      assert.equal(state.turn, seat);
      for (let i = 0; i < 6; i++)
        assert.deepEqual(
          state.hands[i].map((c) => c.id).sort(),
          finalHands[i].map((c) => c.id).sort(),
        );
      assert.deepEqual(
        state.hands
          .flat()
          .map((c) => c.id)
          .sort(),
        cards.map((c) => c.id).sort(),
      );
      fixtures.push({
        id: `dense-${name}-${seat}`,
        category: `dense-${name}`,
        seat,
        state,
        legalOptions: legalPlays(state.hands[seat]).length,
      });
    }
  }
  return fixtures;
}
