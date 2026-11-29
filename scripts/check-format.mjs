import { spawnSync } from 'node:child_process';
import { lstatSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const inventory = spawnSync(
  'git',
  ['ls-files', '--cached', '--others', '--exclude-standard', '-z'],
  { cwd: root, encoding: 'utf8' },
);
if (inventory.error || inventory.status !== 0) {
  console.error(inventory.error?.message || inventory.stderr);
  process.exit(1);
}
// Avoid walking millions of ignored self-play artifacts. Include new source
// files as well as tracked files, and omit files deleted in the working tree.
const paths = inventory.stdout.split('\0').filter((path) => {
  if (!path) return false;
  try {
    return lstatSync(join(root, path)).isFile();
  } catch (error) {
    if (error.code === 'ENOENT') return false;
    throw error;
  }
});
if (paths.length) {
  const result = spawnSync(
    process.execPath,
    [
      'node_modules/prettier/bin/prettier.cjs',
      '--check',
      '--ignore-unknown',
      '--',
      ...paths,
    ],
    { cwd: root, stdio: 'inherit' },
  );
  if (result.error) console.error(result.error.message);
  process.exit(result.status ?? 1);
}
