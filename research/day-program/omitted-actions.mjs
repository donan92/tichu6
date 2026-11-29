import assert from 'node:assert/strict';
import {
  act,
  botAction,
  legalPlays,
  partners,
  recipientSeats,
  team,
} from '../../src/game.js';

export const optionKey = (option) =>
  option.cards
    .map((card) => card.id)
    .sort()
    .join(',');
export const passOption = () => ({
  cards: [],
  play: { kind: 'pass', power: 0, size: 0, bomb: 0 },
});

// Only action metadata is mirrored here. Legality still comes from act(); this
// research adapter does not change engine rules or the deployed decision gates.
export function actionForOption(state, seat, option) {
  if (option.play.kind === 'pass') return { type: 'pass' };
  let wish = 14;
  for (const from of partners(seat)) {
    const id = state.exchanges?.[from]?.[partners(from).indexOf(seat)];
    const received = state.hands[seat].find((card) => card.id === id);
    if (received && !received.special) {
      wish = received.rank;
      break;
    }
  }
  return {
    type: 'play',
    ids: option.cards.map((card) => card.id),
    target:
      partners(seat).find((i) => state.calls[i] && state.hands[i].length) ??
      recipientSeats(state, seat, 'dog')[0],
    wish,
  };
}

/** Disjoint alternative sets within a decision; reservoirs are separate by kind. */
export function omittedChoices(state, seat, action, policyOptions = {}) {
  if (
    state.phase !== 'play' ||
    state.dogPending != null ||
    !['play', 'pass'].includes(action.type)
  )
    return null;
  const hand = state.hands[seat],
    shapes = legalPlays(hand),
    desired = state.wish ? legalPlays(hand, state.top, state.wish) : [],
    legal = desired.length ? desired : legalPlays(hand, state.top);
  let offered = null;
  botAction(state, seat, {
    ...policyOptions,
    chooseOption: (_hand, _shapes, options) => {
      offered = options;
      return options[0];
    },
  });
  const base =
    action.type === 'pass'
      ? passOption()
      : legal.find(
          (option) => optionKey(option) === [...action.ids].sort().join(','),
        );
  assert.ok(base, 'Reference action absent from legal enumeration');
  assert.deepEqual(actionForOption(state, seat, base), action);
  const groups = [];
  if (action.type === 'play') {
    try {
      act(state, seat, { type: 'pass' });
      groups.push({
        category:
          base.cards.length === hand.length ? 'pass-finishing' : 'pass-instead',
        alternatives: [passOption()],
      });
    } catch (error) {
      assert.ok(['error.leadPass', 'error.wishPass'].includes(error.code));
    }
  } else if (legal.length) {
    groups.push({
      category:
        team(state.last) === team(seat) ? 'teammate-yield' : 'bomb-preserved',
      alternatives: legal,
    });
  }
  if (offered) {
    const offeredKeys = new Set(offered.map(optionKey));
    const bombs = legal.filter(
      (option) => option.play.bomb && !offeredKeys.has(optionKey(option)),
    );
    if (bombs.length)
      groups.push({ category: 'filtered-bomb', alternatives: bombs });
  }
  return { shapes, base, groups };
}
