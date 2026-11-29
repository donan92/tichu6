import { Worker } from 'node:worker_threads';
import * as tf from '@tensorflow/tfjs';

export function exportWeights(model) {
  return model
    .getWeights()
    .map((t) => ({ shape: t.shape, data: Float32Array.from(t.dataSync()) }));
}
export function importWeights(model, weights) {
  tf.tidy(() =>
    model.setWeights(weights.map((w) => tf.tensor(w.data, w.shape))),
  );
}
export class ModelWorker {
  constructor(onProgress = () => {}) {
    this.worker = new Worker(new URL('./model-worker.mjs', import.meta.url));
    this.pending = new Map();
    this.counter = 0;
    this.closed = false;
    this.worker.on('message', (message) => {
      if (message.progress) {
        onProgress(message.progress);
        return;
      }
      const request = this.pending.get(message.id);
      if (!request) return;
      this.pending.delete(message.id);
      if (message.error) request.reject(Error(message.error));
      else request.resolve(message.result);
    });
    const rejectAll = (error) => {
      this.closed = true;
      for (const request of this.pending.values()) request.reject(error);
      this.pending.clear();
    };
    this.worker.on('error', rejectAll);
    this.worker.on('exit', (code) =>
      rejectAll(Error(`Model worker exited (${code})`)),
    );
  }
  call(command, args = {}) {
    if (this.closed) return Promise.reject(Error('Model worker is closed'));
    const id = ++this.counter;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.worker.postMessage({ id, command, args });
    });
  }
  async close() {
    this.closed = true;
    await this.worker.terminate();
  }
}
