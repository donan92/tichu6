import assert from 'node:assert/strict';
import {
  isMainThread,
  parentPort,
  workerData,
  Worker,
} from 'node:worker_threads';
import {
  readFileSync,
  writeFileSync,
  renameSync,
  mkdirSync,
  statfsSync,
} from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import { gzipSync } from 'node:zlib';
import { neuralPolicy, predictor } from './neural-policy.js';
import { probeOmittedPair } from './omitted-probe.mjs';
import { scenarioSizes, warmupForPair, auditPair } from './omitted-config.mjs';

const read = (path) => JSON.parse(readFileSync(path));
const hash = (raw) => createHash('sha256').update(raw).digest('hex');
const atomic = (path, value) => {
  writeFileSync(`${path}.tmp`, JSON.stringify(value, null, 2) + '\n');
  renameSync(`${path}.tmp`, path);
};

if (!isMainThread) {
  const model = read(workerData.model),
    predict = predictor(model);
  const policy = neuralPolicy(model, workerData.parameters, 10);
  parentPort.on('message', (task) => {
    const started = performance.now();
    const pairs = Array.from({ length: task.count }, (_, index) =>
      probeOmittedPair({
        namespace: `${workerData.namespace}:${task.scenario}`,
        pair: task.start + index,
        declaration: task.scenario === 'natural' ? null : task.scenario,
        policy,
        predict,
        audit: auditPair(workerData, task.start + index),
        warmupRounds: warmupForPair(workerData, task.start + index),
      }),
    );
    parentPort.postMessage({
      id: task.id,
      pairs,
      elapsedMs: performance.now() - started,
      rss: process.memoryUsage().rss,
    });
  });
} else {
  const config = read(resolve(process.argv[2])),
    out = resolve(config.out);
  assert.equal(
    resolve(config.runtime, 'research/day-program/run-omitted-probe.mjs'),
    fileURLToPath(import.meta.url),
  );
  assert.ok(
    Number.isInteger(config.actors) &&
      config.actors >= 1 &&
      config.actors <= 16,
  );
  const sizes = scenarioSizes(config);
  assert.ok(config.namespace?.length && config.namespace.length <= 150);
  assert.ok(
    config.deadline > Date.now() / 1000 && config.deadline <= 1796010415,
  );
  const sources = read(resolve(config.runtime, 'sources.json'));
  const verify = () => {
    for (const [name, expected] of Object.entries(sources))
      assert.equal(
        hash(readFileSync(resolve(config.runtime, name))),
        expected,
        'Runtime changed',
      );
    assert.equal(
      hash(readFileSync(config.model)),
      config.modelSHA256,
      'Model changed',
    );
    assert.equal(
      hash(readFileSync(config.reference)),
      config.referenceSHA256,
      'Reference changed',
    );
    assert.ok(Date.now() / 1000 < config.deadline, 'Probe deadline reached');
    const disk = statfsSync(out);
    assert.ok(disk.bavail * disk.bsize > 80 * 1024 ** 3, 'Disk safety floor');
    assert.ok(
      process.memoryUsage().rss < 40 * 1024 ** 3,
      'Process memory bound',
    );
  };
  mkdirSync(out, { recursive: false });
  const state = {
    status: 'running',
    startedAt: Date.now(),
    pid: process.pid,
    config,
    sources,
    shards: [],
    completedPairs: 0,
    samples: 0,
    branchMoves: 0,
    originalMoves: 0,
    prefixMoves: 0,
    actorMs: 0,
    peakRss: 0,
  };
  atomic(resolve(out, 'manifest.json'), state);
  const tasks = ['natural', 'small', 'large'].flatMap((scenario) =>
      Array.from({ length: Math.ceil(sizes[scenario] / 4) }, (_, i) => ({
        id: `${scenario}-${String(i * 4).padStart(4, '0')}`,
        scenario,
        start: i * 4,
        count: Math.min(4, sizes[scenario] - i * 4),
      })),
    ),
    parameters = read(config.reference).parameters,
    workers = [];
  let next = 0,
    timer;
  try {
    verify();
    for (let i = 0; i < config.actors; i++)
      workers.push(
        new Worker(new URL(import.meta.url), {
          workerData: {
            variedContext: config.variedContext,
            model: config.model,
            parameters,
            namespace: config.namespace,
          },
        }),
      );
    await Promise.race([
      Promise.all(
        workers.map(async (worker) => {
          while (next < tasks.length) {
            verify();
            const task = tasks[next++];
            const result = await new Promise((accept, reject) => {
              const cleanup = () => {
                worker.off('message', receive);
                worker.off('error', failed);
                worker.off('exit', exited);
              };
              const receive = (value) => {
                cleanup();
                accept(value);
              };
              const failed = (error) => {
                cleanup();
                reject(error);
              };
              const exited = (code) =>
                failed(Error(`Probe actor exited: ${code}`));
              worker.once('message', receive);
              worker.once('error', failed);
              worker.once('exit', exited);
              worker.postMessage(task);
            });
            assert.equal(result.id, task.id);
            assert.deepEqual(
              result.pairs.map((p) => p.pair),
              Array.from({ length: task.count }, (_, i) => task.start + i),
            );
            verify();
            const bytes = gzipSync(JSON.stringify(result.pairs), { level: 1 }),
              filename = `${task.id}.json.gz`;
            writeFileSync(resolve(out, filename), bytes, { flag: 'wx' });
            state.shards.push({
              ...task,
              filename,
              sha256: hash(bytes),
              bytes: bytes.length,
            });
            state.completedPairs += task.count;
            state.samples += result.pairs.reduce(
              (sum, p) => sum + p.samples.length,
              0,
            );
            state.branchMoves += result.pairs.reduce(
              (sum, p) => sum + p.branchMoves,
              0,
            );
            state.originalMoves += result.pairs.reduce(
              (sum, p) =>
                sum + p.original.results.reduce((n, r) => n + r.moves, 0),
              0,
            );
            state.prefixMoves += result.pairs.reduce(
              (sum, p) => sum + p.prefixMoves,
              0,
            );
            state.actorMs += result.elapsedMs;
            state.peakRss = Math.max(state.peakRss, result.rss);
            atomic(resolve(out, 'manifest.json'), state);
          }
        }),
      ),
      new Promise((_, reject) => {
        timer = setTimeout(
          () => reject(Error('Probe deadline reached')),
          (config.deadline - Date.now() / 1000) * 1000,
        );
      }),
    ]);
    assert.equal(
      state.completedPairs,
      Object.values(sizes).reduce((a, b) => a + b, 0),
    );
    assert.equal(state.shards.length, tasks.length);
    state.status = 'complete';
    state.finishedAt = Date.now();
  } catch (error) {
    state.status = 'failed';
    state.error = String(error);
    throw error;
  } finally {
    clearTimeout(timer);
    await Promise.all(workers.map((worker) => worker.terminate()));
    atomic(resolve(out, 'manifest.json'), state);
  }
  console.log(
    JSON.stringify({
      status: state.status,
      pairs: state.completedPairs,
      samples: state.samples,
    }),
  );
}
