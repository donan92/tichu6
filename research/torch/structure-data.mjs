// Adds one deterministic residual-hand feature to unchanged teacher examples.
import {
  closeSync,
  existsSync,
  fsyncSync,
  linkSync,
  openSync,
  unlinkSync,
  writeSync,
} from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import {
  generateImitationRound,
  generateImitationDataset,
} from './imitation-data.mjs';
import {
  appendStructure,
  STRUCTURE_FEATURE_COUNT,
  STRUCTURE_SCHEMA,
} from './structure-feature.mjs';

const augment = (group) => ({ ...group, rows: appendStructure(group.rows) });

export function generateStructureRound(config) {
  const result = generateImitationRound(config);
  return { ...result, groups: result.groups.map(augment) };
}

export function generateStructureDataset(config, emit) {
  if (typeof emit !== 'function') throw Error('Dataset emitter is required');
  const result = generateImitationDataset(config, (group) =>
    emit(augment(group)),
  );
  return {
    ...result,
    featureCount: STRUCTURE_FEATURE_COUNT,
    featureSchema: STRUCTURE_SCHEMA,
  };
}

function main() {
  const { values } = parseArgs({
    options: {
      out: { type: 'string' },
      namespace: { type: 'string' },
      groups: { type: 'string' },
      seed: { type: 'string', default: '0' },
      deadline: { type: 'string' },
    },
  });
  if (!values.out) throw Error('--out is required');
  const config = {
    namespace: values.namespace,
    groups: Number(values.groups),
    seed: Number(values.seed),
    deadline:
      values.deadline === undefined ? Infinity : Number(values.deadline),
  };
  if (existsSync(values.out)) throw Error('Dataset output already exists');
  const partial = `${values.out}.partial`;
  const fd = openSync(partial, 'wx', 0o600);
  try {
    const summary = generateStructureDataset(config, (row) =>
      writeSync(fd, `${JSON.stringify(row)}\n`),
    );
    fsyncSync(fd);
    linkSync(partial, values.out);
    unlinkSync(partial);
    process.stdout.write(`${JSON.stringify(summary)}\n`);
  } finally {
    closeSync(fd);
  }
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
)
  main();
