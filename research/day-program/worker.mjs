import { parentPort } from 'node:worker_threads';
import { simulatePair } from './simulation.mjs';

parentPort.on('message', (task) => {
  if (task === null) {
    parentPort.close();
    return;
  }
  const start = performance.now();
  const pairs = Array.from({ length: task.count }, (_, i) =>
    simulatePair({ ...task, pair: task.start + i }),
  );
  parentPort.postMessage({
    id: task.id,
    model: task.model,
    pairs,
    elapsedMs: performance.now() - start,
    memory: process.memoryUsage(),
  });
});
