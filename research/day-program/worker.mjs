import { parentPort } from 'node:worker_threads';
import { simulatePair } from './simulation.mjs';
import { readFileSync } from 'node:fs';
import { neuralPolicy } from './neural-policy.js';
import { passPolicy } from '../local/pass-policy.mjs';
import { residualPolicy } from './residual-policy.mjs';
import { createChooser } from './policy.js';
import { botAction } from '../../src/game.js';
import { legacyCompatibleAction as legacyAction } from '../bots/legacy-compatible.js';

const policies = new Map();
function policy(specification) {
  if (!specification) return undefined;
  const key = JSON.stringify(specification);
  if (!policies.has(key)) {
    let action;
    if (Array.isArray(specification)) {
      const chooser = createChooser(specification);
      action = (state, seat, options = {}) =>
        botAction(state, seat, { ...options, chooseOption: chooser });
    } else if (specification.kind === 'neural') {
      action = neuralPolicy(
        JSON.parse(readFileSync(specification.path, 'utf8')),
        specification.parameters,
        specification.threshold,
        specification.declarations,
      );
    } else if (specification.kind === 'neural-pass') {
      action = passPolicy(
        JSON.parse(readFileSync(specification.path, 'utf8')),
        JSON.parse(readFileSync(specification.cardBasePath, 'utf8')),
        specification.parameters,
        specification.threshold,
        specification.passThreshold,
      );
    } else if (specification.kind === 'residual') {
      action = residualPolicy(
        JSON.parse(readFileSync(specification.parentPath, 'utf8')),
        JSON.parse(readFileSync(specification.path, 'utf8')),
        specification.parameters,
        specification.threshold,
      );
    } else if (specification.kind === 'legacy') action = legacyAction;
    else throw TypeError('Invalid evaluation policy');
    policies.set(key, action);
  }
  return policies.get(key);
}

parentPort.on('message', (task) => {
  if (task === null) {
    parentPort.close();
    return;
  }
  const start = performance.now();
  const pairs = Array.from({ length: task.count }, (_, i) =>
    simulatePair({
      ...task,
      pair: task.start + i,
      actionForCandidate: policy(task.parameters),
      actionForOpponent: policy(task.opponent),
    }),
  );
  parentPort.postMessage({
    id: task.id,
    model: task.model,
    pairs,
    elapsedMs: performance.now() - start,
    memory: process.memoryUsage(),
  });
});
