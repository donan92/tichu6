// Synthetic full-candidate imitation groups; never reads production records.
import { createHash } from 'node:crypto';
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
import { botAction } from '../../src/game.js';
import { imitationExample } from '../day/experiment.mjs';
import { FEATURE_COUNT } from '../dmc/policy.mjs';
import { sampleRound } from './counterfactual-data.mjs';

const MAX_GROUPS = 16384;
const MAX_OPTIONS = 1024;

function checkDeadline(deadline) {
  if (Date.now() / 1000 >= deadline) throw Error('Generation deadline reached');
}

function validateConfig({ namespace, seed, groups, deadline }) {
  if (
    typeof namespace !== 'string' ||
    namespace.length < 1 ||
    namespace.length > 200 ||
    /[\r\n]/.test(namespace)
  )
    throw Error('Invalid dataset namespace');
  if (!Number.isSafeInteger(seed) || seed < 0 || seed > 2 ** 32 - 1)
    throw Error('Invalid dataset seed');
  if (!Number.isSafeInteger(groups) || groups < 1 || groups > MAX_GROUPS)
    throw Error('Invalid dataset size');
  if (!(deadline === Infinity || (Number.isFinite(deadline) && deadline > 0)))
    throw Error('Invalid deadline');
}

/** Merge indistinguishable physical-card choices before defining negatives. */
export function canonicalGroup(rows, index) {
  if (
    !Array.isArray(rows) ||
    rows.length < 1 ||
    rows.length > MAX_OPTIONS ||
    !Number.isInteger(index) ||
    index < 0 ||
    index >= rows.length
  )
    throw Error('Invalid imitation candidate group');
  const unique = [],
    indices = new Map();
  let teacher;
  for (const [i, row] of rows.entries()) {
    if (
      !Array.isArray(row) ||
      row.length !== FEATURE_COUNT ||
      !row.every((value) => Number.isFinite(value) && Math.abs(value) <= 10000)
    )
      throw Error('Invalid imitation feature row');
    // Compare the float32 values consumed by the model, including -0/0 equality.
    // Keep source precision in the output; both arms cast the same stored rows.
    const key = JSON.stringify(row.map(Math.fround));
    if (!indices.has(key)) {
      indices.set(key, unique.length);
      unique.push([...row]);
    }
    if (i === index) teacher = indices.get(key);
  }
  return {
    rows: unique,
    teacher,
    duplicatesCollapsed: rows.length - unique.length,
  };
}

/** Keep every representable candidate from the engine's legalPlays set. */
export function generateImitationRound({
  namespace,
  seed,
  deadline = Infinity,
  maxGroups = 4,
  onSample,
}) {
  validateConfig({ namespace, seed, groups: maxGroups, deadline });
  if (maxGroups > 4) throw Error('Source-round group bound exceeded');
  const { seat, scenario, samples } = sampleRound({
    namespace,
    seed,
    deadline,
  });
  const groups = [];
  let skippedGroups = 0,
    duplicatesCollapsed = 0;
  for (const { state, history } of samples) {
    if (groups.length === maxGroups) break;
    checkDeadline(deadline);
    const example = imitationExample(
      state,
      seat,
      botAction(state, seat, { allowDeclarations: false }),
      history,
    );
    if (!example) throw Error('Teacher choice unavailable in sampled decision');
    const canonical = canonicalGroup(example.rows, example.index);
    duplicatesCollapsed += canonical.duplicatesCollapsed;
    if (canonical.rows.length < 2) {
      skippedGroups++;
      continue;
    }
    const roundId = `${namespace}:${seed}`;
    groups.push({
      roundId,
      scenario: scenario.name,
      seat,
      rows: canonical.rows,
      teacher: canonical.teacher,
    });
    // Raw synthetic source information stays internal; the CLI exposes a digest.
    onSample?.({ state, history, seat, scenario, roundId });
  }
  return { groups, skippedGroups, duplicatesCollapsed };
}

/** At most four groups share a source-round ID for leakage-free round splits. */
export function generateImitationDataset(config, emit) {
  const { namespace, seed = 0, groups, deadline = Infinity } = config;
  validateConfig({ namespace, seed, groups, deadline });
  if (typeof emit !== 'function') throw Error('Dataset emitter is required');
  const scenarios = {},
    sourceHash = createHash('sha256');
  let produced = 0,
    rounds = 0,
    skippedGroups = 0,
    duplicatesCollapsed = 0;
  while (produced < groups) {
    checkDeadline(deadline);
    if (rounds >= groups * 8 + 14)
      throw Error('Dataset exhausted source-round bound');
    const batch = generateImitationRound({
      namespace,
      seed: seed + rounds++,
      deadline,
      maxGroups: Math.min(4, groups - produced),
      onSample: (sample) => sourceHash.update(`${JSON.stringify(sample)}\n`),
    });
    skippedGroups += batch.skippedGroups;
    duplicatesCollapsed += batch.duplicatesCollapsed;
    for (const row of batch.groups) {
      emit(row);
      scenarios[row.scenario] = (scenarios[row.scenario] ?? 0) + 1;
      produced++;
    }
  }
  return {
    groups: produced,
    rounds,
    scenarios,
    skippedGroups,
    duplicatesCollapsed,
    // Exactly the emitted valid groups, excluding skipped or unused samples.
    sourceStatesHash: sourceHash.digest('hex'),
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
  validateConfig(config);
  checkDeadline(config.deadline);
  if (existsSync(values.out)) throw Error('Dataset output already exists');
  const partial = `${values.out}.partial`;
  const fd = openSync(partial, 'wx', 0o600);
  try {
    const summary = generateImitationDataset(config, (row) =>
      writeSync(fd, `${JSON.stringify(row)}\n`),
    );
    fsyncSync(fd);
    // Exclusive publication cannot overwrite existing evidence. Failures retain
    // their private partial file, and readers see only complete final files.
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
