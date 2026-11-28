// Local-only comparison; both implementations use their own current serializer.
import assert from 'node:assert/strict';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { performance } from 'node:perf_hooks';
import { newGame, startRound, deck } from '../../src/game.js';
const roots = process.argv.slice(2);
assert.equal(roots.length, 2, 'Provide baseline and candidate directories');
const apis = await Promise.all(
  roots.map(async (root) => ({
    ...(await import(
      pathToFileURL(path.resolve(root, 'server/training/records.ts'))
    )),
    ...(await import(
      pathToFileURL(path.resolve(root, 'server/training/bytes.ts'))
    )),
  })),
);
const seed = apis[0].prepareTrainingDecision(
  startRound(newGame(), deck()),
  0,
  { type: 'grand', call: false },
  'human',
);
seed.recordId = 'fixed';
const outputs = new Map();
const results = [];
for (const workload of ['restore-2000', 'append-and-storage-proxy']) {
  for (let repeat = 0; repeat < 5; repeat++) {
    for (const index of repeat % 2 ? [1, 0] : [0, 1]) {
      const api = apis[index];
      const event = structuredClone(seed);
      const raw = {
        sessions: [
          {
            id: 's',
            createdAt: 1,
            updatedAt: 1,
            events: Array.from({ length: 2000 }, (_, i) => ({
              ...event,
              recordId: `e-${i}`,
            })),
          },
        ],
      };
      global.gc?.();
      const start = performance.now();
      let archive;
      if (workload === 'restore-2000')
        archive = api.loadTrainingArchive(raw, 1);
      else {
        archive = api.createTrainingArchive();
        for (let i = 0; i < 2000; i++) {
          api.appendTrainingDecision(
            archive,
            `s-${Math.floor(i / 80)}`,
            { ...event, revision: i },
            1000 + i,
          );
          api.serializeTrainingArchive(archive);
          structuredClone(archive);
        }
      }
      const elapsedMs = performance.now() - start;
      const json = JSON.stringify(archive);
      if (outputs.has(workload)) assert.equal(json, outputs.get(workload));
      else outputs.set(workload, json);
      results.push({
        workload,
        implementation: index ? 'candidate' : 'baseline',
        repeat,
        elapsedMs,
      });
    }
  }
}
console.log(
  JSON.stringify(
    {
      results,
      note: 'Synthetic local CPU comparison, not billed writes or Worker latency; exact archive equality required.',
    },
    null,
    2,
  ),
);
