// Independent 24-hour experiment; never imported by the live game.
import * as tf from '@tensorflow/tfjs';
import { createHash, randomUUID } from 'node:crypto';
import {
  existsSync,
  mkdirSync,
  readFileSync,
  writeFileSync,
  unlinkSync,
  appendFileSync,
} from 'node:fs';
import { resolve } from 'node:path';
import { setImmediate as yieldTurn } from 'node:timers/promises';
import { makeModel, saveModel, loadModel, trainBatch } from '../dmc/policy.mjs';
import {
  round,
  imitate,
  atomic,
  hashFile,
  optimizerState,
  restoreOptimizer,
} from './experiment.mjs';
import { ModelWorker, exportWeights, importWeights } from './parallel.mjs';
import { pairedStatistics } from '../bots/paired-statistics.mjs';

const args = process.argv.slice(2);
const parallel = args.includes('--parallel');
const smoke = args.includes('--smoke'),
  resume = args.includes('--resume');
const value = (name, fallback) =>
  args
    .find((a) => a.startsWith(`--${name}=`))
    ?.split('=')
    .slice(1)
    .join('=') ?? fallback;
const out = resolve(value('out', '.research-private/day-run'));
const hours = Number(value('hours', 24));
if (!Number.isFinite(hours) || hours <= 0 || hours > 24)
  throw Error('hours must be >0 and <=24');
mkdirSync(out, { recursive: true, mode: 0o700 });
const file = (name) => resolve(out, name);
const sourceFiles = [
  'src/game.js',
  'src/messages.js',
  'src/bot-structure.js',
  'src/bot-declaration.js',
  'research/dmc/policy.mjs',
  'research/deep/policy.mjs',
  'research/bots/baseline.js',
  'research/bots/candidate.js',
  'research/bots/paired-statistics.mjs',
  'research/day/experiment.mjs',
  'research/day/train.mjs',
  'research/day/parallel.mjs',
  'research/day/model-worker.mjs',
  'package-lock.json',
];
const sourceHashes = Object.fromEntries(
  sourceFiles.map((p) => [p, hashFile(p)]),
);
if (existsSync(file('status.json')) && !resume)
  throw Error('Output exists; use a new output directory');
if (resume && !existsSync(file('checkpoint.json')))
  throw Error('No committed checkpoint');
if (resume && existsSync(file('final-manifest.json')))
  throw Error(
    'Final evaluation was already opened; review saved results instead of rerunning',
  );
// Exclusive lock, with stale-lock recovery only when the old process is gone.
if (existsSync(file('lock.json'))) {
  const lock = JSON.parse(readFileSync(file('lock.json')));
  let alive = true;
  try {
    process.kill(lock.pid, 0);
  } catch (e) {
    if (e.code === 'ESRCH') alive = false;
    else throw e;
  }
  if (alive) throw Error('Training process already active');
  unlinkSync(file('lock.json'));
}
writeFileSync(file('lock.json'), JSON.stringify({ pid: process.pid }), {
  flag: 'wx',
  mode: 0o600,
});
let stop = false;
process.on('SIGTERM', () => {
  stop = true;
});
process.on('SIGINT', () => {
  stop = true;
});
const config = {
  warmRounds: smoke ? 2 : 1000,
  validationPairs: smoke ? 2 : 256,
  finalPairs: smoke ? 2 : 1000,
  validationIntervalMs: smoke ? 1e12 : 2 * 3600000,
  seeds: [411, 522, 633],
  epsilon: 0.1,
  learningRate: 0.0003,
};
let status = {
  schema: 1,
  status: 'running',
  stage: 'warmup',
  pid: process.pid,
  startedAt: new Date().toISOString(),
  deadline: new Date(Date.now() + hours * 3600000).toISOString(),
  namespace: `six-t-day-${smoke ? 'smoke' : 'train'}-${randomUUID()}`,
  sourceHashes,
  config,
  smoke,
  cycle: 0,
  warmRound: 0,
  nextValidation: 0,
  checkpointGeneration: 0,
  models: config.seeds.flatMap((seed) =>
    ['random', 'warm'].map((arm) => ({
      id: `${arm}-${seed}`,
      seed,
      arm,
      updates: 0,
      warmUpdates: 0,
      moves: 0,
      best: null,
    })),
  ),
  evaluations: [],
  errors: 0,
};
if (resume) {
  status = JSON.parse(readFileSync(file('checkpoint.json')));
  if (JSON.stringify(status.sourceHashes) !== JSON.stringify(sourceHashes))
    throw Error('Resume source mismatch');
  if (status.smoke !== smoke) throw Error('Resume mode mismatch');
  Object.assign(config, status.config);
  status.pid = process.pid;
  status.status = 'running';
}
const models = [];
function progress() {
  status.updatedAt = new Date().toISOString();
  status.memory = {
    rss: process.memoryUsage().rss,
    tensors: tf.memory().numTensors,
    workerTensors: models.map((m) => m.state.workerTensors ?? null),
  };
  atomic(file('status.json'), status);
}
function weightHash(model) {
  const hash = createHash('sha256');
  for (const tensor of model.getWeights())
    hash.update(Buffer.from(tensor.dataSync().buffer));
  return hash.digest('hex');
}
async function checkpoint() {
  const generation = status.checkpointGeneration + 1,
    slot = generation % 2;
  for (const m of models) {
    const modelPath = file(`${m.state.id}-slot${slot}.json`);
    await saveModel(m.model, modelPath);
    m.state.weightHash = weightHash(m.model);
    const optimizerPath = file(`${m.state.id}-adam-slot${slot}.json`);
    atomic(
      optimizerPath,
      m.worker
        ? await m.worker.call('optimizer')
        : await optimizerState(m.optimizer),
    );
    m.state.checkpoint = {
      model: modelPath,
      optimizer: optimizerPath,
      modelHash: hashFile(modelPath),
      optimizerHash: hashFile(optimizerPath),
    };
  }
  status.checkpointGeneration = generation;
  atomic(file('checkpoint.json'), status);
  progress();
}
async function evaluate(
  m,
  namespace,
  pairs,
  opponent = null,
  modelSeats = 3,
  rawPath = null,
) {
  if (m.worker) {
    const results = await m.worker.call('evaluate', {
      namespace,
      start: 0,
      end: pairs,
      opponent,
      modelSeats,
    });
    if (rawPath)
      for (const [pair, margins] of results.entries())
        appendFileSync(rawPath, JSON.stringify({ pair, margins }) + '\n', {
          mode: 0o600,
        });
    return pairedStatistics(results, { resamples: smoke ? 100 : 2000 });
  }
  const results = [];
  for (let seed = 0; seed < pairs; seed++) {
    if (stop) throw Error('Evaluation interrupted');
    const margins = [];
    for (const modelTeam of [0, 1]) {
      const game = round({
        namespace,
        seed,
        model: m.model,
        modelTeam,
        modelSeats,
        opponent: opponent ?? ['baseline', 'production', 'calls'][seed % 3],
      });
      margins.push(game.delta[modelTeam] - game.delta[1 - modelTeam]);
    }
    results.push(margins);
    if (rawPath)
      appendFileSync(rawPath, JSON.stringify({ pair: seed, margins }) + '\n', {
        mode: 0o600,
      });
    if (seed % 16 === 0) {
      status.evaluationProgress = {
        id: m.state.id,
        pair: seed + 1,
        pairs,
        opponent,
      };
      progress();
      await yieldTurn();
    }
  }
  return pairedStatistics(results, { resamples: smoke ? 100 : 2000 });
}
async function validate() {
  status.stage = 'validation';
  progress();
  const validateModel = async (m) => {
    const result = await evaluate(
      m,
      `${status.namespace}:validation`,
      config.validationPairs,
    );
    status.evaluations.push({ id: m.state.id, cycle: status.cycle, ...result });
    if (!m.state.best || result.meanMargin > m.state.best.meanMargin) {
      const path = file(`${m.state.id}-best-${status.cycle}.json`);
      await saveModel(m.model, path);
      m.state.best = {
        path,
        hash: hashFile(path),
        cycle: status.cycle,
        ...result,
      };
    }
    progress();
  };
  if (parallel && models.every((m) => m.worker))
    await Promise.all(models.map(validateModel));
  else for (const m of models) await validateModel(m);
  status.nextValidation = Date.now() + config.validationIntervalMs;
  status.stage = 'training';
  await checkpoint();
}
async function finalEvaluation() {
  // Freeze selection before opening any new final deals; never reselect using them.
  const selected = [...models].sort(
    (a, b) =>
      b.state.best.meanMargin - a.state.best.meanMargin ||
      a.state.id.localeCompare(b.state.id),
  )[0];
  const best = selected.state.best;
  if (hashFile(best.path) !== best.hash)
    throw Error('Selected checkpoint hash mismatch');
  const model = await loadModel(best.path);
  const configurations = [
    { opponent: 'production', seats: 3 },
    { opponent: 'baseline', seats: 3 },
    { opponent: 'calls', seats: 3 },
    { opponent: 'production', seats: 1 },
    { opponent: 'production', seats: 2 },
  ];
  const manifest = {
    selected: selected.state.id,
    checkpoint: best,
    configurations,
    pairs: config.finalPairs,
    namespace: `${status.namespace}:sealed-final`,
    sourceHashes,
    note: 'Round margins, not full-match wins. No automatic deployment.',
  };
  // A resumed interrupted final set is not silently re-opened.
  writeFileSync(
    file('final-manifest.json'),
    JSON.stringify(manifest, null, 2),
    { mode: 0o600, flag: 'wx' },
  );
  const reports = [];
  status.stage = 'final-evaluation';
  progress();
  try {
    for (const c of configurations) {
      const result = await evaluate(
        { model, state: selected.state },
        `${manifest.namespace}:${c.opponent}:${c.seats}`,
        config.finalPairs,
        c.opponent,
        c.seats,
        file(`final-${c.opponent}-${c.seats}.jsonl`),
      );
      reports.push({ ...c, ...result });
      atomic(file('final-report.json'), { manifest, reports, complete: false });
    }
    const primary = reports[0];
    atomic(file('final-report.json'), {
      manifest,
      reports,
      complete: true,
      passesPrimaryGate:
        primary.meanMargin >= 10 && primary.meanMargin95[0] > 0,
      deployed: false,
    });
  } finally {
    model.dispose();
  }
}
try {
  for (const state of status.models) {
    const cp = state.checkpoint;
    if (
      resume &&
      (hashFile(cp.model) !== cp.modelHash ||
        hashFile(cp.optimizer) !== cp.optimizerHash)
    )
      throw Error('Checkpoint corruption');
    const model = resume ? await loadModel(cp.model) : makeModel(state.seed);
    const optimizer = tf.train.adam(config.learningRate);
    if (resume)
      await restoreOptimizer(optimizer, JSON.parse(readFileSync(cp.optimizer)));
    state.initialWeightHash ??= weightHash(model);
    models.push({ state, model, optimizer });
  }
  if (!resume) {
    atomic(file('manifest.json'), status);
    await checkpoint();
  }
  progress();
  // Identical teacher deals and initial seeds in both arms; only warm arm gets
  // these extra imitation updates. Count this extra compute separately.
  for (
    ;
    status.warmRound < config.warmRounds &&
    !stop &&
    Date.now() < Date.parse(status.deadline);
  ) {
    const data = round({
      namespace: `${status.namespace}:imitation`,
      seed: status.warmRound,
      imitation: true,
    });
    for (const m of models.filter((m) => m.state.arm === 'warm')) {
      m.state.warmLoss = imitate(m.model, m.optimizer, data.demonstrations);
      m.state.warmUpdates++;
    }
    status.warmRound++;
    if (status.warmRound % 25 === 0) await checkpoint();
    progress();
    await yieldTurn();
  }
  if (
    !stop &&
    status.warmRound === config.warmRounds &&
    !status.evaluations.length
  ) {
    // Reset Adam for both arms before matched RL updates.
    for (const m of models) {
      m.optimizer.dispose();
      m.optimizer = tf.train.adam(config.learningRate);
    }
    await validate();
  }
  if (parallel && !stop) {
    await Promise.all(
      models.map(async (m) => {
        m.worker = new ModelWorker((p) => {
          status.evaluationProgress = { id: m.state.id, ...p };
          progress();
        });
        await m.worker.call('init', {
          seed: m.state.seed,
          learningRate: config.learningRate,
          weights: exportWeights(m.model),
          optimizer: await optimizerState(m.optimizer),
        });
      }),
    );
  }
  status.execution = {
    modelWorkers: parallel ? models.length : 0,
    backend: 'tensorflowjs-cpu',
    migratedAt: status.execution?.migratedAt,
  };
  let lastCheckpoint = Date.now();
  while (
    !stop &&
    Date.now() < Date.parse(status.deadline) &&
    (!smoke || status.cycle < 3)
  ) {
    status.stage = 'training';
    // Finish a six-model cycle atomically; same decks/opponents per seed/arm.
    const update = async (m) => {
      const cycle = status.cycle;
      const selfPlay = cycle % 4 === 0;
      const request = {
        namespace: `${status.namespace}:rl:${m.state.seed}`,
        seed: cycle,
        modelTeam: selfPlay ? null : cycle % 2,
        opponent: ['production', 'baseline', 'calls'][cycle % 3],
        epsilon: config.epsilon,
      };
      let data;
      if (m.worker) {
        data = await m.worker.call('train', request);
        importWeights(m.model, data.weights);
        m.state.loss = data.loss;
        m.state.workerTensors = data.tensors;
      } else {
        data = round({ ...request, model: m.model });
        m.state.loss = trainBatch(
          m.model,
          m.optimizer,
          data.samples,
          data.delta,
        );
      }
      if (!Number.isFinite(m.state.loss)) throw Error('Non-finite DMC loss');
      m.state.updates++;
      m.state.moves += data.moves;
    };
    if (parallel) await Promise.all(models.map(update));
    else for (const m of models) await update(m);
    status.cycle++;
    if (Date.now() >= status.nextValidation) await validate();
    else if (Date.now() - lastCheckpoint >= 60000 || status.cycle % 25 === 0) {
      await checkpoint();
      lastCheckpoint = Date.now();
    }
    if (status.cycle % 100 === 0)
      appendFileSync(
        file('learning.jsonl'),
        JSON.stringify({
          cycle: status.cycle,
          time: new Date().toISOString(),
          models: status.models.map((m) => ({
            id: m.id,
            updates: m.updates,
            loss: m.loss,
          })),
        }) + '\n',
        { mode: 0o600 },
      );
    progress();
    await yieldTurn();
  }
  await checkpoint();
  if (!stop) {
    await validate();
    await finalEvaluation();
  }
  status.status = stop ? 'stopped' : 'complete';
  status.finishedAt = new Date().toISOString();
  progress();
} catch (error) {
  status.status = stop ? 'stopped' : 'failed';
  status.error = String(error);
  status.errors += Number(!stop);
  progress();
  // Last committed generation remains resumable even after an interrupted batch.
  if (!stop) process.exitCode = 1;
} finally {
  for (const m of models) {
    if (m.worker) await m.worker.close();
    m.optimizer.dispose();
    m.model.dispose();
  }
  unlinkSync(file('lock.json'));
}
