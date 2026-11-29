import { botAction } from '../../src/game.js';
import { createChooser } from './policy.js';
import { calibratedPolicy } from './declaration-policy.js';
import {
  FEATURE_COUNT,
  OWN_FEATURE_COUNT,
  FEATURE_VERSION,
  featureBuilder,
} from './neural-features.js';

/** Portable CPU inference shared by evaluation and bundled application policies. */
export function predictor(model) {
  const sizes = [FEATURE_COUNT, 256, 128, 64, 1];
  if (
    model.featureVersion !== FEATURE_VERSION ||
    model.layers?.length !== 4 ||
    model.mean?.length !== FEATURE_COUNT ||
    model.scale?.length !== FEATURE_COUNT ||
    !model.mean.every(Number.isFinite) ||
    !model.scale.every((n) => Number.isFinite(n) && n >= 0.05 - 1e-8)
  )
    throw TypeError('Invalid choice network normalization');
  const layers = model.layers.map((layer, index) => {
    if (
      layer.weight?.length !== sizes[index + 1] ||
      layer.bias?.length !== sizes[index + 1] ||
      !layer.bias.every(Number.isFinite) ||
      layer.weight.some(
        (row) => row.length !== sizes[index] || !row.every(Number.isFinite),
      )
    )
      throw TypeError('Invalid choice network layer');
    return {
      weight: layer.weight.map((row) => Float64Array.from(row)),
      bias: Float64Array.from(layer.bias),
    };
  });
  const mean = Float64Array.from(model.mean),
    scale = Float64Array.from(model.scale);
  const validate = (features) => {
    if (features.length !== FEATURE_COUNT || !features.every(Number.isFinite))
      throw TypeError('Invalid choice input');
  };
  const evaluate = (features, prefix, partial) => {
    validate(features);
    const begin = prefix?.length ?? 0;
    for (let i = 0; i < begin; i++)
      if (!Object.is(features[i], prefix[i]))
        throw TypeError('Changed neural choice prefix');
    let values = new Float64Array(FEATURE_COUNT);
    for (let i = begin; i < FEATURE_COUNT; i++)
      values[i] = (features[i] - mean[i]) / scale[i];
    for (let i = 0; i < layers.length; i++) {
      const { weight, bias } = layers[i],
        output = new Float64Array(bias.length);
      for (let target = 0; target < bias.length; target++) {
        let value = i === 0 && partial ? partial[target] : bias[target];
        const row = weight[target];
        // Resume the original accumulation order; never sum a later suffix
        // separately or reassociate multiply/add operations.
        for (let source = i === 0 ? begin : 0; source < values.length; source++)
          value += row[source] * values[source];
        output[target] = i === layers.length - 1 ? value : Math.tanh(value);
      }
      values = output;
    }
    const points = values[0] * 400;
    if (!Number.isFinite(points)) throw Error('Nonfinite choice prediction');
    return points;
  };
  const predict = (features) => evaluate(features);
  predict.withPrefix = (features, count) => {
    validate(features);
    if (!Number.isInteger(count) || count < 0 || count > FEATURE_COUNT)
      throw TypeError('Invalid neural choice prefix length');
    const prefix = features.slice(0, count),
      normalized = Float64Array.from(
        prefix,
        (value, i) => (value - mean[i]) / scale[i],
      ),
      { weight, bias } = layers[0],
      partial = Float64Array.from(bias);
    for (let target = 0; target < partial.length; target++) {
      let value = bias[target];
      for (let source = 0; source < count; source++)
        value += weight[target][source] * normalized[source];
      partial[target] = value;
    }
    return (row) => evaluate(row, prefix, partial);
  };
  return predict;
}

export function neuralPolicy(model, parameters, threshold = 0, declarations) {
  const chooser = neuralChooser(model, parameters, threshold);
  const action = (state, seat, { allowDeclarations = true } = {}) =>
    botAction(state, seat, {
      allowDeclarations,
      chooseOption: chooser(state, seat),
    });
  return declarations === undefined
    ? action
    : calibratedPolicy(action, declarations);
}

/** The same chooser is used by policy execution and counterfactual collection. */
export function neuralChooser(model, parameters, threshold = 0) {
  if (!Number.isFinite(threshold) || threshold < 0)
    throw TypeError('Invalid threshold');
  const predict = predictor(model),
    reference = createChooser(parameters);
  return (state, seat) => (hand, shapes, options, context) => {
    const base = reference(hand, shapes, options, context);
    if (options.length < 2) return base;
    const encode = featureBuilder(state, seat, shapes);
    const baseFeatures = encode(base);
    const predictChoice = predict.withPrefix(baseFeatures, OWN_FEATURE_COUNT);
    const baseValue = predictChoice(baseFeatures);
    let best = base,
      bestValue = baseValue + threshold;
    for (const option of options)
      if (option !== base) {
        const value = predictChoice(encode(option));
        if (value > bestValue) {
          best = option;
          bestValue = value;
        }
      }
    return best;
  };
}
