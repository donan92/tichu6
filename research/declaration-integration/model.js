import artifact from './model.json' with { type: 'json' };

const ids = Array.from(
  { length: 104 },
  (_, i) =>
    `${Math.floor(i / 52)}-${Math.floor((i % 52) / 13)}-${(i % 13) + 2}`,
).concat(['mahjong', 'dog', 'phoenix', 'dragon']);
const faces = new Map(ids.map((id, i) => [id, i < 104 ? i % 52 : i - 52]));

function longestRun(present, first, minimum) {
  let length = 0,
    best = 0,
    end = 0;
  present.forEach((exists, index) => {
    length = exists ? length + 1 : 0;
    if (length >= minimum && length >= best) {
      best = length;
      end = first + index;
    }
  });
  return [best, end];
}

// Only known own cards and seat enter the model; never accept a game state.
export function declarationFeatures({ ownIds, firstTenIds, focalSeat }) {
  if (!Number.isInteger(focalSeat) || focalSeat < 0 || focalSeat > 5)
    throw new TypeError('Invalid seat');
  for (const [cards, count] of [
    [ownIds, 18],
    [firstTenIds, 10],
  ]) {
    if (
      !Array.isArray(cards) ||
      cards.length !== count ||
      new Set(cards).size !== count ||
      cards.some((id) => !faces.has(id))
    )
      throw new TypeError('Invalid own cards');
  }
  if (firstTenIds.some((id) => !ownIds.includes(id)))
    throw new TypeError('First ten not in own hand');
  const raw = Array(118).fill(0);
  ownIds.forEach((id) => raw[faces.get(id)]++);
  firstTenIds.forEach((id) => raw[56 + faces.get(id)]++);
  raw[112 + focalSeat] = 1;
  const suits = Array.from({ length: 4 }, (_, i) =>
    raw.slice(i * 13, (i + 1) * 13),
  );
  const counts = Array.from({ length: 13 }, (_, i) =>
    suits.reduce((sum, suit) => sum + suit[i], 0),
  );
  return raw.concat(
    counts,
    ...[2, 3, 4].map((n) => counts.map((count) => Number(count >= n))),
    longestRun([raw[52] > 0, ...counts.map(Boolean)], 1, 5),
    longestRun(
      counts.map((n) => n >= 2),
      2,
      2,
    ),
    ...suits.map((suit) => longestRun(suit.map(Boolean), 2, 5)),
  );
}

// Fixed 182->32->16->1 ReLU ensemble. No optimizer, WASM, network or RNG.
// Float64 arithmetic matches the original CPU prediction contract.
export function predictSmallDeclaration(observation) {
  const inputs = declarationFeatures(observation).map(
    (x, i) => (x - artifact.mean[i]) / artifact.std[i],
  );
  let total = 0;
  for (const layers of artifact.networks) {
    let values = inputs;
    layers.forEach(({ weight, bias }, layer) => {
      values = weight.map((row, output) => {
        let value = bias[output];
        for (let input = 0; input < row.length; input++)
          value += row[input] * values[input];
        return layer === 2 ? value : Math.max(0, value);
      });
    });
    total += values[0] * artifact.targetScale;
  }
  return total / artifact.networks.length;
}

export function learnedSmallAction(state, seat) {
  // Restrict deployment candidate to the context actually represented in training.
  // The usual heuristic still handles later play and already-declared tables.
  if (
    state.phase !== 'exchange' ||
    state.calls.some(Boolean) ||
    state.exchanges[seat] ||
    state.played[seat] ||
    state.finish.length
  )
    return null;
  const prediction = predictSmallDeclaration({
    ownIds: state.hands[seat].map((card) => card.id),
    firstTenIds: state.first[seat],
    focalSeat: seat,
  });
  return prediction > 0 ? { type: 'tichu' } : null;
}
