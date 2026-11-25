import { parentPort } from 'node:worker_threads';
import * as tf from '@tensorflow/tfjs';
import { makeModel, trainBatch } from '../dmc/policy.mjs';
import { round, optimizerState, restoreOptimizer } from './experiment.mjs';
import { exportWeights, importWeights } from './parallel.mjs';
let model, optimizer;
async function handle(command, args) {
  if (command === 'init') {
    model?.dispose();
    optimizer?.dispose();
    model = makeModel(args.seed);
    importWeights(model, args.weights);
    optimizer = tf.train.adam(args.learningRate);
    if (args.optimizer) await restoreOptimizer(optimizer, args.optimizer);
    return { backend: tf.getBackend() };
  }
  if (!model) throw Error('Worker model not initialized');
  if (command === 'train') {
    const data = round({ ...args, model });
    const loss = trainBatch(model, optimizer, data.samples, data.delta);
    if (!Number.isFinite(loss)) throw Error('Non-finite DMC loss');
    return {
      loss,
      moves: data.moves,
      weights: exportWeights(model),
      tensors: tf.memory().numTensors,
    };
  }
  if (command === 'optimizer') return optimizerState(optimizer);
  if (command === 'evaluate') {
    const results = [];
    for (let seed = args.start ?? 0; seed < args.end; seed++) {
      const margins = [];
      for (const modelTeam of [0, 1]) {
        const game = round({
          namespace: args.namespace,
          seed,
          model,
          modelTeam,
          modelSeats: args.modelSeats,
          opponent:
            args.opponent ?? ['baseline', 'production', 'calls'][seed % 3],
        });
        margins.push(game.delta[modelTeam] - game.delta[1 - modelTeam]);
      }
      results.push(margins);
      if (seed % 16 === 0)
        parentPort.postMessage({
          progress: {
            pair: seed + 1,
            pairs: args.end,
            opponent: args.opponent,
          },
        });
    }
    return results;
  }
  throw Error('Unknown worker command');
}
// Serialize requests within each worker; models never share an optimizer/RNG.
let queue = Promise.resolve();
parentPort.on('message', ({ id, command, args }) => {
  queue = queue.then(async () => {
    try {
      parentPort.postMessage({ id, result: await handle(command, args) });
    } catch (error) {
      parentPort.postMessage({ id, error: String(error) });
    }
  });
});
