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
  'research/day-program/policy.js',
  'research/day-program/simulation.mjs',
  'research/day-program/pool.mjs',
  'research/day-program/worker.mjs',
  'research/day-program/bridge.mjs',
  'research/day-program/PLAN.md',
  'research/day-program/PILOT.md',
  'research/torch/day_program.py',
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
