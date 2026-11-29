import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import {
  mkdtempSync,
  readFileSync,
  writeFileSync,
  mkdirSync,
  rmSync,
} from 'node:fs';
import { join, resolve } from 'node:path';
import { tmpdir } from 'node:os';
import { createHash } from 'node:crypto';

test('final freezer captures exact committed main files, rejects dirty/other branches, and excludes ignored data', (t) => {
  const folder = mkdtempSync(join(tmpdir(), 'tichu-final-freeze-'));
  t.after(() => rmSync(folder, { recursive: true, force: true }));
  const root = join(folder, 'repository');
  mkdirSync(root);
  const git = (...args) =>
    execFileSync('git', args, { cwd: root, stdio: 'pipe' });
  git('init', '-b', 'main');
  git('config', 'user.name', 'Freeze Test');
  git('config', 'user.email', 'freeze@example.invalid');
  writeFileSync(join(root, '.gitignore'), 'private/\n');
  writeFileSync(join(root, 'package.json'), '{"type":"module"}\n');
  mkdirSync(join(root, 'src'));
  writeFileSync(join(root, 'src/model.json'), '{"weights":[1,2,3]}\n');
  mkdirSync(join(root, 'private'));
  writeFileSync(join(root, 'private/credential'), 'test-only-ignored-value');
  git('add', '.');
  git('commit', '-m', 'Synthetic fixture');
  const run = (name) =>
    spawnSync(
      process.execPath,
      [resolve('research/day-program/freeze-final.mjs'), join(folder, name)],
      { cwd: root, encoding: 'utf8' },
    );
  const result = run('frozen');
  assert.equal(result.status, 0, result.stderr);
  const sources = JSON.parse(readFileSync(join(folder, 'frozen/sources.json')));
  assert.deepEqual(Object.keys(sources).sort(), [
    '.gitignore',
    'package.json',
    'src/model.json',
  ]);
  for (const [name, hash] of Object.entries(sources)) {
    const bytes = readFileSync(join(folder, 'frozen', name));
    assert.deepEqual(bytes, readFileSync(join(root, name)));
    assert.equal(createHash('sha256').update(bytes).digest('hex'), hash);
  }
  const checkpoint = JSON.parse(
    readFileSync(join(folder, 'frozen/checkpoint.json')),
  );
  assert.equal(checkpoint.commit, git('rev-parse', 'HEAD').toString().trim());
  assert.equal(checkpoint.finalDealsOpened, false);
  assert.equal(checkpoint.releaseAuthorized, false);
  assert.notEqual(
    run('frozen').status,
    0,
    'Existing runtime cannot be overwritten',
  );
  writeFileSync(join(root, 'src/uncommitted.js'), 'export const value = 1;');
  assert.match(run('dirty').stderr, /Commit all source/);
  git('add', '.');
  git('commit', '-m', 'Synthetic additional source');
  git('switch', '-c', 'other');
  assert.match(run('branch').stderr, /requires main/);
});
