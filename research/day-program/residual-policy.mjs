import { featureBuilder } from './neural-features.js';
import { neuralPolicy, predictor } from './neural-policy.js';
import {
  actionForOption,
  omittedChoices,
  optionKey,
} from './omitted-actions.mjs';

/** Parent action is the default; learn exceptions only from own/public features. */
export function residualChooser(
  parent,
  parentPredict,
  residualPredict,
  threshold,
) {
  if (!Number.isFinite(threshold) || threshold < 0)
    throw TypeError('Invalid residual threshold');
  return (state, seat, options = {}) => {
    const action = parent(state, seat, options);
    const boundary = omittedChoices(state, seat, action, options);
    if (!boundary?.groups.length) return action;
    const encode = featureBuilder(state, seat, boundary.shapes);
    let best = boundary.base,
      bestValue = residualPredict(encode(best)) + threshold;
    for (const group of boundary.groups) {
      const proposed =
        group.alternatives.length === 1
          ? group.alternatives[0]
          : group.alternatives
              .map((option) => ({
                option,
                value: parentPredict(encode(option)),
              }))
              .sort(
                (a, b) =>
                  b.value - a.value ||
                  optionKey(a.option).localeCompare(optionKey(b.option)),
              )[0].option;
      const value = residualPredict(encode(proposed));
      if (!Number.isFinite(value) || !Number.isFinite(bestValue))
        throw Error('Nonfinite residual prediction');
      if (value > bestValue) {
        best = proposed;
        bestValue = value;
      }
    }
    return best === boundary.base ? action : actionForOption(state, seat, best);
  };
}

export function residualPolicy(parentModel, model, parameters, threshold) {
  return residualChooser(
    neuralPolicy(parentModel, parameters, 10),
    predictor(parentModel),
    predictor(model),
    threshold,
  );
}
