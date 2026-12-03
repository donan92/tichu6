import {
  isMainThread,
  parentPort,
  workerData,
  Worker,
} from 'node:worker_threads';
import {
  mkdirSync,
  readFileSync,
  writeFileSync,
  renameSync,
  statfsSync,
} from 'node:fs';
import { resolve } from 'node:path';
import { createHash } from 'node:crypto';
import { gzipSync } from 'node:zlib';
import { parseArgs } from 'node:util';
import assert from 'node:assert/strict';
import { generateChoices } from './choice-data.mjs';
import { generatePassChoices } from '../local/pass-data.mjs';
import { FEATURE_COUNT, FEATURE_VERSION } from './neural-features.js';
import { neuralChooser, neuralPolicy } from './neural-policy.js';

const digest = (bytes) => createHash('sha256').update(bytes).digest('hex');
const atomic = (path, object) => {
  writeFileSync(`${path}.tmp`, JSON.stringify(object, null, 2) + '\n');
  renameSync(`${path}.tmp`, path);
};

if (!isMainThread) {
  const policyBase =
    workerData.actionSpace === 'pass'
      ? neuralPolicy(
          workerData.cardBase,
          workerData.parameters,
          workerData.threshold,
        )
      : null;
  const chooserFactory = workerData?.parent
    ? neuralChooser(
        workerData.parent,
        workerData.parameters,
        workerData.threshold,
      )
    : null;
  parentPort.on('message', (task) => {
    const started = performance.now();
    const games = Array.from({ length: task.count }, (_, i) =>
      (workerData.actionSpace === 'pass'
        ? generatePassChoices
        : generateChoices)({
        namespace: task.namespace,
        game: task.start + i,
        parameters: task.parameters,
        audit:
          task.start + i <
          (workerData.actionSpace === 'pass' ? 54 : task.curriculum ? 12 : 4),
        fastHistory: task.fastHistory,
        curriculum: task.curriculum,
        chooserFactory,
        cardBase: workerData.cardBase,
        policyBase,
        threshold: workerData.threshold,
      }),
    );
    const bytes = gzipSync(JSON.stringify(games), { level: 1 });
    const filename = `games-${String(task.start).padStart(7, '0')}.json.gz`;
    writeFileSync(resolve(task.out, filename), bytes, { flag: 'wx' });
    parentPort.postMessage({
      start: task.start,
      count: task.count,
      filename,
      bytes: bytes.length,
      sha256: digest(bytes),
      samples: games.reduce((sum, game) => sum + game.samples.length, 0),
      rows: games.reduce((sum, game) => sum + game.branches, 0),
      moves: games.reduce(
        (sum, game) => sum + game.moves + game.prefixMoves + game.branchMoves,
        0,
      ),
      elapsedMs: performance.now() - started,
      memory: process.memoryUsage(),
    });
  });
} else {
  const { values } = parseArgs({
    options: {
      out: { type: 'string' },
      model: { type: 'string' },
      namespace: { type: 'string' },
      games: { type: 'string', default: '4096' },
      actors: { type: 'string', default: '14' },
      deadline: { type: 'string' },
      'fast-history': { type: 'boolean', default: false },
      curriculum: { type: 'string' },
      parent: { type: 'string' },
      'action-space': { type: 'string', default: 'cards' },
      'card-base': { type: 'string' },
      'parent-threshold': { type: 'string', default: '10' },
    },
  });
  assert.ok(['cards', 'pass'].includes(values['action-space']));
  assert.ok(
    values['action-space'] !== 'pass' ||
      (values.parent && values['card-base'] && !values.curriculum),
  );
  const cardBaseBytes = values['card-base']
    ? readFileSync(values['card-base'])
    : null;
  const cardBase = cardBaseBytes ? JSON.parse(cardBaseBytes) : null;
  const games = Number(values.games),
    actors = Number(values.actors),
    deadline = Number(values.deadline);
  assert.ok(Number.isInteger(games) && games > 0 && games <= 1000000);
  assert.ok(Number.isInteger(actors) && actors > 0 && actors <= 16);
  assert.ok(Number.isFinite(deadline) && deadline > Date.now() / 1000);
  assert.ok(values.namespace?.length && values.namespace.length <= 200);
  assert.ok(!values.curriculum || values.curriculum === 'declaration-v1');
  const out = resolve(values.out),
    modelBytes = readFileSync(values.model);
  const parameters = JSON.parse(modelBytes).parameters;
  const parentBytes = values.parent ? readFileSync(values.parent) : null;
  const parent = parentBytes ? JSON.parse(parentBytes) : null;
  const threshold = Number(values['parent-threshold']);
  if (parent) neuralChooser(parent, parameters, threshold);
  mkdirSync(out, { recursive: false });
  if (parentBytes)
    writeFileSync(resolve(out, 'parent.json'), parentBytes, { flag: 'wx' });
  if (cardBaseBytes)
    writeFileSync(resolve(out, 'card-base.json'), cardBaseBytes, {
      flag: 'wx',
    });
  const manifest = {
    ...(values['action-space'] === 'pass'
      ? { actionSpace: 'pass-v1', cardBaseSHA256: digest(cardBaseBytes) }
      : {}),
    status: 'running',
    namespace: values.namespace,
    games,
    actors,
    deadline,
    fastHistory: values['fast-history'],
    ...(values.curriculum ? { curriculum: values.curriculum } : {}),
    ...(parentBytes
      ? {
          continuation:
            values['action-space'] === 'pass'
              ? 'pass-base-v1'
              : 'neural-parent-v1',
          parentSHA256: digest(parentBytes),
          parentThreshold: threshold,
        }
      : {}),
    featureCount: FEATURE_COUNT,
    featureVersion: FEATURE_VERSION,
    parameters,
    modelSHA256: digest(modelBytes),
    startedAt: Date.now(),
    pid: process.pid,
    shards: [],
    completedGames: 0,
    samples: 0,
    rows: 0,
    moves: 0,
    bytes: 0,
    peakRss: 0,
  };
  const workers = Array.from(
    { length: actors },
    () =>
      new Worker(new URL(import.meta.url), {
        workerData: {
          parent,
          parameters,
          threshold,
          cardBase,
          actionSpace: values['action-space'],
        },
      }),
  );
  let next = 0,
    closing = false;
  const saved = () =>
    atomic(resolve(out, 'manifest.json'), {
      ...manifest,
      updatedAt: Date.now(),
      elapsedMs: Date.now() - manifest.startedAt,
    });
  const assign = (worker) => {
    if (Date.now() / 1000 >= deadline) throw Error('Data deadline reached');
    const disk = statfsSync(out);
    if (
      disk.bavail * disk.bsize < 80 * 2 ** 30 ||
      manifest.bytes > 120 * 2 ** 30
    )
      throw Error('Data disk safety limit');
    if (next >= games) return;
    const start = next,
      count = Math.min(32, games - next);
    next += count;
    worker.postMessage({
      start,
      count,
      out,
      namespace: values.namespace,
      parameters,
      fastHistory: values['fast-history'],
      curriculum: values.curriculum ?? null,
    });
  };
  try {
    saved();
    await new Promise((done, fail) => {
      for (const worker of workers) {
        worker.on('error', fail);
        worker.on('exit', (code) => {
          if (!closing) fail(Error(`Data actor exited: ${code}`));
        });
        worker.on('message', (shard) => {
          try {
            assert.ok(
              !manifest.shards.some((item) => item.start === shard.start),
            );
            manifest.shards.push(shard);
            manifest.completedGames += shard.count;
            for (const key of ['samples', 'rows', 'moves', 'bytes'])
              manifest[key] += shard[key];
            manifest.peakRss = Math.max(manifest.peakRss, shard.memory.rss);
            saved();
            if (manifest.completedGames === games) done();
            else assign(worker);
          } catch (error) {
            fail(error);
          }
        });
        assign(worker);
      }
    });
    manifest.status = 'complete';
    manifest.shards.sort((a, b) => a.start - b.start);
  } catch (error) {
    manifest.status = 'failed';
    manifest.error = String(error);
    throw error;
  } finally {
    closing = true;
    await Promise.all(workers.map((worker) => worker.terminate()));
    saved();
  }
  console.log(
    JSON.stringify({
      status: manifest.status,
      games,
      samples: manifest.samples,
      rows: manifest.rows,
      moves: manifest.moves,
      elapsedMs: Date.now() - manifest.startedAt,
    }),
  );
}
