import { mkdirSync, readFileSync, writeFileSync, copyFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { createHash } from 'node:crypto';

const root = resolve(process.argv[2]);
const paths = [
  'src/game.js',
  'src/messages.js',
  'src/bot-structure.js',
  'src/bot-declaration.js',
  'research/duplicate-plan/strategy.js',
  'research/bots/verify-declarations.mjs',
  'research/bots/paired-statistics.mjs',
  'research/bots/baseline.js',
  'research/bots/legacy-compatible.js',
  'research/day-program/policy.js',
  'research/day-program/simulation.mjs',
  'research/day-program/simulation-act.js',
  'research/day-program/pool.mjs',
  'research/day-program/worker.mjs',
  'research/day-program/bridge.mjs',
  'research/day-program/PLAN.md',
  'research/day-program/PILOT.md',
  'research/day-program/NEURAL_PILOT.md',
  'research/day-program/neural-features.js',
  'research/day-program/neural-policy.js',
  'research/day-program/neural-parity.mjs',
  'research/day-program/neural-benchmark.mjs',
  'research/day-program/archive-benchmark.mjs',
  'research/day-program/NEURAL_DEVELOPMENT.md',
  'research/day-program/NEURAL_SCALE.md',
  'research/day-program/SCALE_DEVELOPMENT.md',
  'research/day-program/NEURAL_WIDE.md',
  'research/day-program/FINAL_CONFIRMATION.md',
  'research/day-program/confirmation-analysis.mjs',
  'research/day-program/COMPACT_VALIDATION.md',
  'research/day-program/compact-pilot-results.json',
  'research/day-program/choice-data.mjs',
  'research/day-program/choice-generator.mjs',
  'research/day-program/choice-audit.mjs',
  'research/torch/day_program.py',
  'research/torch/repair_day_pilot.py',
  'research/torch/train_day_choice.py',
  'research/torch/day_neural_pipeline.py',
  'research/torch/validate_day_compact.py',
  'research/torch/validate_day_neural.py',
  'research/torch/day_scale_pipeline.py',
  'research/torch/validate_day_neural_wide.py',
  'research/torch/validate_day_scale.py',
  'research/torch/confirm_day_final.py',
  'research/torch/pyproject.toml',
  'research/torch/uv.lock',
];
mkdirSync(root, { recursive: false });
const sources = {};
for (const path of paths) {
  const bytes = readFileSync(path);
  const destination = resolve(root, path);
  mkdirSync(dirname(destination), { recursive: true });
  copyFileSync(path, destination);
  sources[path] = createHash('sha256').update(bytes).digest('hex');
}
writeFileSync(resolve(root, 'package.json'), '{"type":"module"}\n', {
  flag: 'wx',
});
writeFileSync(
  resolve(root, 'sources.json'),
  JSON.stringify(sources, null, 2) + '\n',
  { flag: 'wx' },
);
console.log(JSON.stringify({ root, files: paths.length }));
