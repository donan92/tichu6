import {
  Worker,
  isMainThread,
  parentPort,
  workerData,
} from 'node:worker_threads';
import { readFileSync, writeFileSync, renameSync } from 'node:fs';
import { resolve } from 'node:path';
import { explorePair, summarize } from './action-opportunity.mjs';
import { neuralPolicy } from '../day-program/neural-policy.js';

const read = (path) => JSON.parse(readFileSync(path));
if (!isMainThread) {
  const model = read(resolve(workerData.out, 'parent.json'));
  const reference = read(resolve(workerData.out, 'reference.json'));
  const policy = neuralPolicy(model, reference.parameters, reference.threshold);
  parentPort.on('message', (pair) => {
    parentPort.postMessage(
      explorePair({
        namespace: workerData.namespace,
        pair,
        policy,
        deadline: workerData.deadline,
      }),
    );
  });
} else {
  const out = resolve(process.argv[2]);
  const config = read(resolve(out, 'manifest.json'));
  const results = [],
    workers = [];
  const save = (name, value) => {
    const path = resolve(out, name);
    writeFileSync(path + '.tmp', JSON.stringify(value, null, 2) + '\n');
    renameSync(path + '.tmp', path);
  };
  let next = 0;
  try {
    await Promise.all(
      Array.from(
        { length: Math.min(config.actors, config.pairs) },
        () =>
          new Promise((done, fail) => {
            const worker = new Worker(new URL(import.meta.url), {
              workerData: { ...config, out },
            });
            workers.push(worker);
            worker.on('error', fail);
            worker.on('exit', (code) => {
              if (code) fail(Error('Worker exited ' + code));
            });
            worker.on('message', (result) => {
              try {
                writeFileSync(
                  resolve(out, 'pair-' + result.pair + '.json'),
                  JSON.stringify(result),
                  { flag: 'wx' },
                );
                results.push(result);
                save('progress.json', {
                  completedPairs: results.length,
                  pairs: config.pairs,
                });
                if (next < config.pairs) worker.postMessage(next++);
                else done();
              } catch (error) {
                fail(error);
              }
            });
            worker.postMessage(next++);
          }),
      ),
    );
    results.sort((a, b) => a.pair - b.pair);
    save('opportunity-report.json', summarize(results));
  } finally {
    await Promise.all(workers.map((worker) => worker.terminate()));
  }
}
