import * as tf from '@tensorflow/tfjs';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, renameSync } from 'node:fs';
import {
  act,
  botAction,
  classify,
  deck,
  newGame,
  startRound,
  team,
} from '../../src/game.js';
import { botAction as baseline } from '../bots/baseline.js';
import { candidate } from '../bots/candidate.js';
import { decide, features, optionsFor } from '../dmc/policy.mjs';

export const opponents = {
  production: botAction,
  baseline,
  calls: (s, seat) =>
    candidate(s, seat, 'calls', {
      grandThreshold: 5.5,
      smallThreshold: 7,
      structureWeight: 15,
    }),
};
export function random(namespace, seed) {
  let counter = 0;
  return () =>
    createHash('sha256')
      .update(`${namespace}:${seed}:${counter++}`)
      .digest()
      .readUInt32LE(0) / 4294967296;
}
export function deal(namespace, seed) {
  const cards = deck(),
    rng = random(namespace, seed);
  for (let i = cards.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [cards[i], cards[j]] = [cards[j], cards[i]];
  }
  return cards;
}
// No other player's card identities, private exchange choices or engine logs
// cross the learned policy boundary. Opponent arrays expose lengths only.
export function observation(s, seat) {
  return {
    phase: s.phase,
    hands: s.hands.map((hand, index) =>
      index === seat
        ? hand.map((c) => ({ ...c }))
        : Array(hand.length).fill(null),
    ),
    calls: [...s.calls],
    scores: [...s.scores],
    turn: s.turn,
    top: s.top ? structuredClone(s.top) : null,
    wish: s.wish,
    last: s.last,
    finish: [...s.finish],
    passed: [...s.passed],
    pile: s.pile.map((c) => ({ ...c })),
  };
}
export function actionKey(action) {
  return action.type === 'pass'
    ? 'pass'
    : `${[...(action.ids || [])].sort().join(',')}:${action.phoenixRank || ''}`;
}
export function imitationExample(s, seat, action, history) {
  if (s.phase !== 'play' || !['play', 'pass'].includes(action.type))
    return null;
  const visible = observation(s, seat),
    options = optionsFor(visible, seat);
  if (options.length < 2) return null;
  if (action.type === 'play')
    action = {
      ...action,
      phoenixRank: classify(
        action.ids.map((id) => s.hands[seat].find((c) => c.id === id)),
        s.top,
        action.phoenixRank,
      )?.phoenixRank,
    };
  const index = options.findIndex(
    (o) =>
      actionKey(
        o.play.kind === 'pass'
          ? { type: 'pass' }
          : {
              type: 'play',
              ids: o.cards.map((c) => c.id),
              phoenixRank: o.play.phoenixRank,
            },
      ) === actionKey(action),
  );
  if (index < 0) throw Error('Teacher action missing from legal candidate set');
  return {
    rows: options.map((o) => features(visible, seat, o, history)),
    index,
  };
}
export function imitate(model, optimizer, samples) {
  if (!samples.length) return 0;
  // Small pairwise margins initialize ranking without huge Q-value magnitudes.
  const loss = optimizer.minimize(
    () =>
      tf.tidy(() => {
        const terms = samples.map((sample) => {
          const q = model.apply(tf.tensor2d(sample.rows)).reshape([-1]);
          const chosen = q.slice([sample.index], [1]);
          const targets = tf
            .oneHot(tf.tensor1d([sample.index], 'int32'), sample.rows.length)
            .reshape([-1]);
          return tf
            .relu(q.sub(chosen).add(0.1))
            .mul(tf.scalar(1).sub(targets))
            .mean()
            .add(q.square().mean().mul(0.01));
        });
        return tf.stack(terms).mean();
      }),
    true,
  );
  const value = loss.dataSync()[0];
  loss.dispose();
  if (!Number.isFinite(value)) throw Error('Non-finite imitation loss');
  return value;
}
export function round({
  namespace,
  seed,
  model = null,
  modelTeam = null,
  modelSeats = 3,
  opponent = 'production',
  epsilon = 0,
  imitation = false,
}) {
  let s = startRound(newGame(), deal(`${namespace}:deck`, seed));
  const rng = random(`${namespace}:policy`, seed),
    history = [],
    samples = [],
    demonstrations = [];
  let moves = 0,
    seen = 0,
    demoSeen = 0;
  const retain = (array, sample, count) => {
    if (!sample) return count;
    count++;
    if (array.length < 32) array.push(sample);
    else {
      const index = Math.floor(rng() * count);
      if (index < 32) array[index] = sample;
    }
    return count;
  };
  while (!['roundEnd', 'matchEnd'].includes(s.phase)) {
    if (++moves > 2000) throw Error('Round exceeded move bound');
    const seat =
      s.phase === 'grand'
        ? s.ready.findIndex((v) => !v)
        : s.phase === 'exchange'
          ? s.exchanges.findIndex((v) => !v)
          : s.phase === 'trick'
            ? s.last
            : s.turn;
    const isModel =
      !!model &&
      (modelTeam === null ||
        (team(seat) === modelTeam && Math.floor(seat / 2) < modelSeats));
    let action;
    if (isModel && s.phase === 'play') {
      const result = decide(
        model,
        observation(s, seat),
        seat,
        rng,
        epsilon,
        history,
      );
      action = result.action;
      seen = retain(samples, result.sample, seen);
    } else
      action = (
        isModel || imitation ? opponents.production : opponents[opponent]
      )(s, seat);
    if (imitation)
      demoSeen = retain(
        demonstrations,
        imitationExample(s, seat, action, history),
        demoSeen,
      );
    const before = s;
    s = act(s, seat, action);
    if (action.type !== 'exchange') {
      const entry = { seat, type: action.type };
      if (action.type === 'play')
        entry.cards = action.ids.map((id) => {
          const c = before.hands[seat].find((c) => c.id === id);
          return {
            rank: c.rank,
            suit: c.suit,
            ...(c.special ? { special: c.special } : {}),
          };
        });
      history.push(entry);
      if (history.length > 128) history.shift();
    }
  }
  if (s.delta?.length !== 2 || !s.delta.every(Number.isFinite))
    throw Error('Missing terminal outcome');
  return { delta: s.delta, moves, samples, demonstrations };
}
export function hashFile(path) {
  return createHash('sha256').update(readFileSync(path)).digest('hex');
}
export function atomic(path, value) {
  writeFileSync(path + '.tmp', JSON.stringify(value, null, 2) + '\n', {
    mode: 0o600,
  });
  renameSync(path + '.tmp', path);
}
export async function optimizerState(optimizer) {
  const weights = await optimizer.getWeights();
  const serial = weights.map(({ name, tensor }) => ({
    name,
    shape: tensor.shape,
    dtype: tensor.dtype,
    data: Array.from(tensor.dataSync()),
  }));
  // Adam returns live moment variables; only its synthetic iteration tensor is owned here.
  weights[0]?.tensor.dispose();
  return serial;
}
export async function restoreOptimizer(optimizer, state) {
  const weights = state.map((w) => ({
    name: w.name,
    tensor: tf.tensor(w.data, w.shape, w.dtype),
  }));
  try {
    await optimizer.setWeights(weights);
  } finally {
    weights.forEach((w) => w.tensor.dispose());
  }
}
