import assert from 'node:assert/strict';
import { Worker } from 'node:worker_threads';

export class ActorPool {
  constructor(count) {
    assert.ok(Number.isInteger(count) && count >= 1 && count <= 16);
    this.workers = Array.from(
      { length: count },
      () => new Worker(new URL('./worker.mjs', import.meta.url)),
    );
    this.pending = null;
    this.broken = null;
    this.closing = false;
    for (const worker of this.workers) {
      worker.on('message', (result) => this.receive(worker, result));
      worker.on('error', (error) => this.fail(error));
      worker.on('exit', (code) => {
        if (!this.closing)
          this.fail(Error(`Actor exited unexpectedly: ${code}`));
      });
    }
  }
  fail(error) {
    this.broken = error;
    if (this.pending) {
      this.pending.reject(error);
      this.pending = null;
    }
  }
  receive(worker, result) {
    const pending = this.pending;
    if (!pending) return;
    try {
      assert.ok(!pending.received.has(result.id));
      pending.received.add(result.id);
      pending.results[result.model].push(...result.pairs);
      pending.actorMs += result.elapsedMs;
      pending.peakRss = Math.max(pending.peakRss, result.memory.rss);
      if (pending.next < pending.tasks.length)
        worker.postMessage(pending.tasks[pending.next++]);
      if (pending.received.size === pending.tasks.length) {
        for (const rows of pending.results) {
          rows.sort((a, b) => a.pair - b.pair);
          assert.deepEqual(
            rows.map((row) => row.pair),
            Array.from(
              { length: pending.pairs },
              (_, i) => pending.pairStart + i,
            ),
          );
        }
        this.pending = null;
        pending.resolve({
          models: pending.results,
          actorMs: pending.actorMs,
          peakRss: pending.peakRss,
          elapsedMs: performance.now() - pending.started,
        });
      }
    } catch (error) {
      this.fail(error);
    }
  }
  async evaluate({
    namespace,
    models,
    pairs,
    mode = 'round',
    scenario = 'team',
    opponent,
    fastHistory = false,
    pairStart = 0,
    declaration = null,
    trackCalls = false,
  }) {
    if (this.broken) throw this.broken;
    assert.equal(this.pending, null, 'One batch per pool at a time');
    assert.equal(typeof trackCalls, 'boolean');
    assert.ok(declaration === null || ['small', 'large'].includes(declaration));
    assert.ok(!declaration || mode === 'round');
    assert.ok(
      Array.isArray(models) && models.length >= 1 && models.length <= 64,
    );
    assert.ok(Number.isInteger(pairs) && pairs >= 1 && pairs <= 4096);
    assert.ok(
      Number.isSafeInteger(pairStart) &&
        pairStart >= 0 &&
        Number.isSafeInteger(pairStart + pairs),
    );
    const tasks = models.flatMap((parameters, model) =>
      Array.from({ length: Math.ceil(pairs / 8) }, (_, chunk) => ({
        namespace,
        parameters,
        model,
        start: pairStart + chunk * 8,
        count: Math.min(8, pairs - chunk * 8),
        mode,
        scenario,
        opponent,
        fastHistory,
        declaration,
        trackCalls,
        id: `${model}:${chunk}`,
      })),
    );
    return new Promise((resolve, reject) => {
      this.pending = {
        tasks,
        next: 0,
        received: new Set(),
        results: models.map(() => []),
        pairs,
        pairStart,
        started: performance.now(),
        actorMs: 0,
        peakRss: 0,
        resolve,
        reject,
      };
      for (const worker of this.workers)
        if (this.pending.next < tasks.length)
          worker.postMessage(tasks[this.pending.next++]);
    });
  }
  async close() {
    this.closing = true;
    if (this.pending) this.fail(Error('Pool closed during work'));
    await Promise.all(this.workers.map((worker) => worker.terminate()));
  }
}
