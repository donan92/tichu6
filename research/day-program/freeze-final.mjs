// Freeze a clean committed main checkpoint without guessing its dependencies.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { dirname, resolve } from 'node:path';
import { lstatSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';

assert.equal(
  process.argv.length,
  3,
  'Usage: freeze-final.mjs new-runtime-directory',
);
const git = (...args) =>
  execFileSync('git', args, { encoding: 'utf8' }).trimEnd();
const repository = git('rev-parse', '--show-toplevel');
assert.equal(
  resolve(process.cwd()),
  resolve(repository),
  'Run from repository root',
);
assert.equal(
  git('branch', '--show-current'),
  'main',
  'Final runtime requires main',
);
assert.equal(
  git('status', '--porcelain'),
  '',
  'Commit all source changes before final freeze',
);
const commit = git('rev-parse', 'HEAD');
const names = git('ls-files', '-z').split('\0').filter(Boolean);
const files = names.map((name) => {
  assert.ok(
    lstatSync(name).isFile() && !lstatSync(name).isSymbolicLink(),
    'Final snapshot must contain regular tracked files only',
  );
  return [name, readFileSync(name)];
});
const output = resolve(process.argv[2]);
mkdirSync(output, { recursive: false });
const sources = {};
for (const [name, bytes] of files) {
  const target = resolve(output, name);
  mkdirSync(dirname(target), { recursive: true });
  writeFileSync(target, bytes, { flag: 'wx' });
  sources[name] = createHash('sha256').update(bytes).digest('hex');
}
assert.equal(
  git('rev-parse', 'HEAD'),
  commit,
  'Checkpoint changed during freeze',
);
assert.equal(
  git('status', '--porcelain'),
  '',
  'Working tree changed during freeze',
);
for (const [name, expected] of Object.entries(sources))
  assert.equal(
    createHash('sha256').update(readFileSync(name)).digest('hex'),
    expected,
    'Source changed during freeze',
  );
writeFileSync(
  resolve(output, 'sources.json'),
  JSON.stringify(sources, null, 2) + '\n',
  { flag: 'wx' },
);
writeFileSync(
  resolve(output, 'checkpoint.json'),
  JSON.stringify(
    {
      commit,
      branch: 'main',
      createdAt: new Date().toISOString(),
      node: process.version,
      files: files.length,
      scope:
        'All regular tracked repository files; ignored data, environments and credentials excluded',
      finalDealsOpened: false,
      releaseAuthorized: false,
    },
    null,
    2,
  ) + '\n',
  { flag: 'wx' },
);
console.log(JSON.stringify({ output, commit, files: files.length }));
