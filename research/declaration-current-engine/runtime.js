import { declarationFeatures } from '../declaration-integration/model.js';

export function createDeclarationPolicy(artifact) {
  if (
    artifact.schema !== 1 ||
    !Number.isFinite(artifact.threshold) ||
    !Number.isFinite(artifact.targetScale) ||
    artifact.targetScale <= 0 ||
    artifact.mean.length !== 182 ||
    !artifact.mean.every(Number.isFinite) ||
    artifact.std.length !== 182 ||
    !artifact.std.every((x) => Number.isFinite(x) && x > 0) ||
    artifact.networks.length !== 2
  )
    throw new TypeError('Invalid declaration model');
  for (const layers of artifact.networks) {
    if (layers.length !== 3) throw new TypeError('Invalid layer count');
    let width = 182;
    for (const [index, height] of [32, 16, 1].entries()) {
      const { weight, bias } = layers[index];
      if (
        weight.length !== height ||
        bias.length !== height ||
        !bias.every(Number.isFinite) ||
        weight.some(
          (row) => row.length !== width || !row.every(Number.isFinite),
        )
      )
        throw new TypeError('Invalid layer');
      width = height;
    }
  }
  const predict = (observation) => {
    const input = declarationFeatures(observation).map(
      (value, i) => (value - artifact.mean[i]) / artifact.std[i],
    );
    let total = 0;
    for (const layers of artifact.networks) {
      let values = input;
      layers.forEach(({ weight, bias }, layer) => {
        values = weight.map((row, i) => {
          let value = bias[i];
          for (let j = 0; j < row.length; j++) value += row[j] * values[j];
          return layer < 2 ? Math.max(0, value) : value;
        });
      });
      total += values[0] * artifact.targetScale;
    }
    return total / 2;
  };
  const action = (state, seat) => {
    if (
      state.phase !== 'exchange' ||
      state.calls.some(Boolean) ||
      state.exchanges[seat] ||
      state.played[seat] ||
      state.finish.length
    )
      return null;
    return predict({
      ownIds: state.hands[seat].map((c) => c.id),
      firstTenIds: state.first[seat],
      focalSeat: seat,
    }) > artifact.threshold
      ? { type: 'tichu' }
      : null;
  };
  return { predict, action };
}
