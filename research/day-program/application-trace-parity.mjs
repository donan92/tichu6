import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { createHash } from 'node:crypto';
import {
  Worker,
  isMainThread,
  parentPort,
  workerData,
} from 'node:worker_threads';
import { botPolicy, botPolicySpecification } from '../../src/bot-policy.ts';
import { simulatePair } from './simulation.mjs';
import { packNetwork } from '../../scripts/pack-bot-network.mjs';

const read = (path) => JSON.parse(readFileSync(path));
const hash = (path) =>
  createHash('sha256').update(readFileSync(path)).digest('hex');

if (!isMainThread) {
  let actions = 0;
  for (const task of workerData) {
    const actual = simulatePair({
      ...task.request,
      pair: task.expected.pair,
      actionForCandidate: botPolicy.action,
    });
    assert.deepEqual(
      actual,
      task.expected,
      'Application changed a frozen match trace',
    );
    actions += actual.results.reduce((sum, row) => sum + row.moves, 0);
  }
  parentPort.postMessage({
    pairs: workerData.length,
    actions,
    rss: process.memoryUsage().rss,
  });
} else {
  const calibration = process.argv.at(-1) === '--calibration';
  assert.equal(
    process.argv.length,
    calibration ? 7 : 6,
    'Usage: application-trace-parity.mjs replication-root frozen-runtime do-preflight output [--calibration]',
  );
  const [root, runtime, preflight, output] = process.argv
    .slice(2, 6)
    .map((p) => resolve(p));
  const manifest = read(resolve(root, 'manifest.json'));
  const receiptRoot = calibration ? resolve(root, '..') : root;
  const receipt = read(resolve(receiptRoot, 'exit-receipt.json'));
  assert.equal(receipt.verifiedSession, calibration ? 19227 : 26361);
  assert.equal(receipt.exitCode, 0);
  for (const name of ['manifest.json', 'status.json'])
    assert.equal(
      hash(resolve(root, name)),
      calibration ? receipt.stages.replicate[name] : receipt[name],
    );
  assert.equal(read(resolve(root, 'status.json')).status, 'complete');
  const modelIndex = calibration ? 2 : 0;
  if (calibration) {
    assert.equal(manifest.stage, 'replicate');
    assert.equal(
      hash(resolve(receiptRoot, 'result.json')),
      receipt['result.json'],
    );
    assert.deepEqual(read(resolve(receiptRoot, 'result.json')).decision, {
      selectedThreshold: 5,
      promoted: true,
      releaseAuthorized: false,
    });
    assert.equal(manifest.models[modelIndex].threshold, 5);
  } else assert.equal(manifest.sourceIndices[0], 16);
  for (const [name, digest] of Object.entries(manifest.sources))
    assert.equal(hash(resolve(runtime, name)), digest);
  const model = manifest.models[modelIndex];
  assert.deepEqual(botPolicySpecification.parameters, model.parameters);
  assert.equal(botPolicySpecification.threshold, model.threshold);
  assert.deepEqual(botPolicySpecification.declarations, model.declarations);
  assert.equal(hash(model.path), manifest.artifacts[model.path]);
  assert.deepEqual(
    botPolicySpecification.packed,
    packNetwork(read(model.path)).artifact,
  );
  const names = new Set([
    ...Object.keys(read(resolve(preflight, 'manifest.json')).sources),
    'research/day-program/simulation.mjs',
    'research/day-program/application-trace-parity.mjs',
  ]);
  const sources = Object.fromEntries(
    [...names].map((name) => [name, hash(name)]),
  );
  for (const [name, expected] of Object.entries(
    read(resolve(preflight, 'manifest.json')).sources,
  ))
    assert.equal(
      sources[name],
      expected,
      'Application differs from frozen DO preflight',
    );
  const inputs = {},
    tasks = [];
  const counts = { fullMatches: 0, diagnosticRounds: 0 };
  for (const [
    scenario,
    [pairs, mode, configuration, declaration],
  ] of Object.entries(manifest.scenarios)) {
    const path = resolve(root, `${scenario}-${modelIndex}.json`);
    inputs[path] = hash(path);
    const cell = read(path);
    assert.deepEqual(cell.model, model);
    assert.equal(cell.pairs.length, pairs);
    for (const [pair, expected] of cell.pairs.entries()) {
      assert.equal(expected.pair, pair);
      tasks.push({
        expected,
        request: {
          namespace: `${manifest.namespace}:${scenario}`,
          parameters: model.parameters,
          mode,
          scenario: configuration,
          declaration,
          fastHistory: true,
        },
      });
    }
    counts[mode === 'match' ? 'fullMatches' : 'diagnosticRounds'] += pairs * 2;
  }
  const started = performance.now();
  const workers = [];
  let timer;
  try {
    const results = await Promise.race([
      Promise.all(
        Array.from(
          { length: 16 },
          (_, index) =>
            new Promise((resolveResult, reject) => {
              const worker = new Worker(new URL(import.meta.url), {
                workerData: tasks.filter((_, i) => i % 16 === index),
              });
              workers.push(worker);
              let result;
              worker.once('message', (value) => {
                result = value;
              });
              worker.once('error', reject);
              worker.once('exit', (code) => {
                if (code || !result)
                  reject(Error(`Parity worker failed: ${code}`));
                else resolveResult(result);
              });
            }),
        ),
      ),
      new Promise((_, reject) => {
        timer = setTimeout(
          () => reject(Error('Parity deadline')),
          calibration ? 1800000 : 600000,
        );
      }),
    ]);
    for (const [path, digest] of Object.entries({ ...sources, ...inputs }))
      assert.equal(hash(path), digest, 'Parity input changed during execution');
    for (const [name, digest] of Object.entries(manifest.sources))
      assert.equal(
        hash(resolve(runtime, name)),
        digest,
        'Frozen oracle changed during execution',
      );
    assert.equal(
      results.reduce((n, row) => n + row.pairs, 0),
      tasks.length,
    );
    const report = {
      purpose:
        'Exact application replay of completed development games; no new strength evidence',
      policyVersion: botPolicy.version,
      modelSHA256: hash(model.path),
      manifestSHA256: hash(resolve(root, 'manifest.json')),
      sources,
      inputHashes: Object.fromEntries(
        Object.entries(inputs).map(([path, digest]) => [
          path.split('/').at(-1),
          digest,
        ]),
      ),
      ...counts,
      pairs: tasks.length,
      actions: results.reduce((n, row) => n + row.actions, 0),
      actors: workers.length,
      peakProcessRss: Math.max(...results.map((row) => row.rss)),
      elapsedMs: performance.now() - started,
      passed: true,
      releaseAuthorized: false,
    };
    writeFileSync(output, JSON.stringify(report, null, 2) + '\n', {
      flag: 'wx',
    });
    console.log(
      JSON.stringify({ ...counts, actions: report.actions, passed: true }),
    );
  } finally {
    clearTimeout(timer);
    await Promise.allSettled(workers.map((worker) => worker.terminate()));
  }
}
