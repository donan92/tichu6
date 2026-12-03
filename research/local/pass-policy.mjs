import { legalPlays } from '../../src/game.js';
import { featureBuilder } from '../day-program/neural-features.js';
import { neuralPolicy, predictor } from '../day-program/neural-policy.js';

const idsKey = (ids) => [...ids].sort().join(',');
export function passChoice(state, seat, action) {
  if (
    state.phase !== 'play' ||
    state.turn !== seat ||
    state.dogPending != null ||
    action.type !== 'play' ||
    !state.top
  )
    return null;
  // Same own-hand wish constraint as act(pass), without cloning hidden hands.
  if (state.wish && legalPlays(state.hands[seat], state.top, state.wish).length)
    return null;
  const shapes = legalPlays(state.hands[seat]);
  const selected = legalPlays(state.hands[seat], state.top).find(
    (o) => idsKey(o.cards.map((c) => c.id)) === idsKey(action.ids),
  );
  if (!selected) throw Error('Baseline play absent from legal options');
  const options = [
    selected,
    { cards: [], play: { kind: 'pass', power: 0, size: 0, bomb: 0 } },
  ];
  return {
    rows: options.map(featureBuilder(state, seat, shapes)),
    actions: [action, { type: 'pass' }],
  };
}

export function passPolicy(
  model,
  cardBase,
  parameters,
  threshold,
  passThreshold = 5,
) {
  if (!Number.isFinite(passThreshold) || passThreshold < 0)
    throw TypeError('Invalid pass threshold');
  const baseline = neuralPolicy(cardBase, parameters, threshold);
  const predict = predictor(model);
  return (state, seat, options) => {
    const action = baseline(state, seat, options);
    const choice = passChoice(state, seat, action);
    if (!choice) return action;
    return predict(choice.rows[1]) > predict(choice.rows[0]) + passThreshold
      ? choice.actions[1]
      : action;
  };
}
