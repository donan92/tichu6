import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import {
  existsSync,
  mkdtempSync,
  readFileSync,
  statSync,
  writeFileSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { botAction, classify, deck, newGame, startRound } from '../src/game.js';
import { imitationExample, observation } from '../research/day/experiment.mjs';
import { features, optionsFor } from '../research/dmc/policy.mjs';
import { sampleRound } from '../research/torch/counterfactual-data.mjs';
import {
  canonicalGroup,
  generateImitationDataset,
  generateImitationRound,
} from '../research/torch/imitation-data.mjs';

const cards = deck();
const rank = (value, count = 1) =>
  cards.filter((card) => !card.special && card.rank === value).slice(0, count);
function playing(hand) {
  const state = startRound(newGame(), cards);
  state.phase = 'play';
  state.turn = 0;
  state.hands[0] = hand;
  state.played.fill(true);
  return state;
}
function example(state, history = []) {
  const action = botAction(state, 0);
  const result = imitationExample(state, 0, action, history);
  return {
    action,
    result,
    canonical: canonicalGroup(result.rows, result.index),
  };
}

test('canonical groups merge exact physical-copy aliases and remap the teacher', () => {
  const state = playing(
    cards.filter((card) => card.rank === 7 && card.suit === 0),
  );
  const { rows } = imitationExample(state, 0, botAction(state, 0), []);
  assert.deepEqual(rows[0], rows[1]);
  const group = canonicalGroup(rows, 1);
  assert.equal(group.teacher, 0);
  assert.equal(group.duplicatesCollapsed, 1);
  assert.equal(group.rows.length, rows.length - 1);
  assert.deepEqual(group.rows[0], rows[1]);
  const frozen = structuredClone(rows);
  group.rows[0][0] = 5;
  assert.deepEqual(rows, frozen, 'canonical rows do not alias their inputs');
  assert.equal(canonicalGroup([rows[0], rows[0]], 1).rows.length, 1);
  const closeA = Array(221).fill(0),
    closeB = Array(221).fill(-0);
  closeA[0] = 0.1;
  closeB[0] = 0.1 + 1e-12;
  const closeGroup = canonicalGroup([closeA, closeB], 1);
  assert.equal(closeGroup.rows.length, 1);
  assert.equal(closeGroup.teacher, 0);
  assert.deepEqual(closeGroup.rows[0], closeA);
  for (const [bad, index] of [
    [[], 0],
    [Array(1025).fill(rows[0]), 0],
    [[rows[0]], 1],
    [[rows[0].slice(1)], 0],
    [[rows[0].map(() => Infinity)], 0],
    [[rows[0].map(() => 10001)], 0],
  ])
    assert.throws(() => canonicalGroup(bad, index), /Invalid imitation/);
});

test('full groups preserve canonical Phoenix and pass teachers from the real engine', () => {
  const phoenix = cards.find((card) => card.special === 'phoenix');
  const phoenixState = playing([...rank(7, 2), phoenix]);
  const chosen = example(phoenixState);
  assert.ok(chosen.action.ids.includes(phoenix.id));
  const options = optionsFor(observation(phoenixState, 0), 0);
  const expected = options.find((option) => option.cards.length === 3);
  assert.deepEqual(
    chosen.canonical.rows[chosen.canonical.teacher],
    features(observation(phoenixState, 0), 0, expected, []),
  );
  assert.equal(
    chosen.canonical.rows.length,
    new Set(chosen.result.rows.map((row) => JSON.stringify(row))).size,
  );

  const passState = playing([...rank(7), ...rank(14)]);
  const top = rank(13);
  passState.top = { ...classify(top), cards: top };
  passState.last = 2;
  passState.pile = top;
  const pass = example(passState);
  assert.equal(pass.action.type, 'pass');
  const passOption = optionsFor(observation(passState, 0), 0).find(
    (option) => option.play.kind === 'pass',
  );
  assert.deepEqual(
    pass.canonical.rows[pass.canonical.teacher],
    features(observation(passState, 0), 0, passOption, []),
  );
});

test('opponent identities and private engine fields never change rows or teacher', () => {
  const state = playing([...rank(7, 2), ...rank(14)]);
  const history = [{ seat: 2, type: 'pass' }];
  const original = structuredClone({ state, history });
  const modified = structuredClone(state);
  for (let seat = 1; seat < 6; seat++)
    modified.hands[seat] = modified.hands[seat].map((card, index) => ({
      ...card,
      id: `hidden-${seat}-${index}`,
      rank: 2 + ((index + seat) % 13),
      suit: (index + seat) % 4,
      special: undefined,
    }));
  modified.exchanges = [{ secret: 'private-choice' }];
  modified.receipts = [{ secret: 'private-receipt' }];
  modified.log = [{ secret: 'private-log' }];
  assert.deepEqual(example(state, history), example(modified, history));
  assert.deepEqual({ state, history }, original);
});

test('sampled full groups keep all unique choices, seven call contexts and alternating seats', () => {
  const namespace = 'imitation-contexts';
  const contexts = new Set();
  for (let seed = 0; seed < 7; seed++) {
    const sampled = sampleRound({ namespace, seed });
    const original = structuredClone(sampled.samples);
    const expected = sampled.samples
      .map(({ state, history }) => {
        const raw = imitationExample(
          state,
          sampled.seat,
          botAction(state, sampled.seat),
          history,
        );
        return canonicalGroup(raw.rows, raw.index);
      })
      .filter((group) => group.rows.length > 1);
    const generated = generateImitationRound({ namespace, seed });
    assert.ok(generated.groups.length > 0 && generated.groups.length <= 4);
    assert.equal(generated.groups.length, expected.length);
    for (const [index, group] of generated.groups.entries()) {
      contexts.add(group.scenario);
      assert.deepEqual(Object.keys(group).sort(), [
        'roundId',
        'rows',
        'scenario',
        'seat',
        'teacher',
      ]);
      assert.equal(group.roundId, `${namespace}:${seed}`);
      assert.equal(group.seat, seed % 2);
      assert.deepEqual(group.rows, expected[index].rows);
      assert.equal(group.teacher, expected[index].teacher);
      assert.ok(
        group.rows.every(
          (row) => row.length === 221 && row.every(Number.isFinite),
        ),
      );
    }
    assert.deepEqual(sampled.samples, original);
  }
  assert.equal(contexts.size, 7);
});

test('determinism, emitted source hashes and complete source-round identities are preserved', () => {
  const config = { namespace: 'imitation-deterministic', groups: 7 };
  const left = [],
    right = [];
  const summary = generateImitationDataset(config, (row) => left.push(row));
  assert.deepEqual(
    generateImitationDataset(config, (row) => right.push(row)),
    summary,
  );
  assert.deepEqual(left, right);
  assert.equal(summary.groups, 7);
  assert.ok(
    [...Map.groupBy(left, (row) => row.roundId).values()].every(
      (rows) => rows.length <= 4,
    ),
  );
  const hash = createHash('sha256');
  let count = 0;
  for (let seed = 0; seed < summary.rounds; seed++) {
    const round = generateImitationRound({
      namespace: config.namespace,
      seed,
      maxGroups: Math.min(4, 7 - count),
      onSample: (source) => hash.update(`${JSON.stringify(source)}\n`),
    });
    count += round.groups.length;
  }
  assert.equal(summary.sourceStatesHash, hash.digest('hex'));
  assert.notEqual(
    generateImitationDataset({ ...config, seed: 1 }, () => {}).sourceStatesHash,
    summary.sourceStatesHash,
  );
});

test('invalid and expired configurations stop before emitting groups', () => {
  const config = { namespace: 'imitation-bounds', groups: 1 };
  for (const patch of [
    { namespace: '' },
    { namespace: 'bad\nnamespace' },
    { groups: 0 },
    { groups: 16385 },
    { seed: -1 },
    { seed: 2 ** 32 },
    { deadline: NaN },
    { deadline: 1 },
  ])
    assert.throws(
      () =>
        generateImitationDataset({ ...config, ...patch }, () =>
          assert.fail('must not emit'),
        ),
      /Invalid|deadline/,
    );
  assert.throws(
    () =>
      generateImitationRound({ namespace: 'bounded', seed: 0, maxGroups: 5 }),
    /bound/,
  );
});

test('deadline expiry between sampled decisions stops a partially processed round', (t) => {
  t.mock.timers.enable({ apis: ['Date'], now: 1000000 });
  let processed = 0;
  assert.throws(
    () =>
      generateImitationRound({
        namespace: 'imitation-contexts',
        seed: 0,
        deadline: 1001,
        onSample: () => {
          processed++;
          t.mock.timers.tick(2000);
        },
      }),
    /deadline/,
  );
  assert.equal(processed, 1);
});

test('CLI is deterministic, private and exclusive, retaining failed partial evidence', () => {
  const directory = mkdtempSync(join(tmpdir(), 'six-t-imitation-'));
  const file = join(directory, 'data.jsonl');
  const args = [
    'research/torch/imitation-data.mjs',
    '--out',
    file,
    '--namespace',
    'imitation-cli',
    '--groups',
    '2',
  ];
  const invoke = (argv = args) =>
    spawnSync(process.execPath, argv, { encoding: 'utf8' });
  const result = invoke();
  assert.equal(result.status, 0, result.stderr);
  const summary = JSON.parse(result.stdout);
  const expected = [];
  assert.deepEqual(
    generateImitationDataset({ namespace: 'imitation-cli', groups: 2 }, (row) =>
      expected.push(row),
    ),
    summary,
  );
  const original = readFileSync(file, 'utf8');
  assert.deepEqual(
    original
      .trim()
      .split('\n')
      .map((line) => JSON.parse(line)),
    expected,
  );
  assert.equal(statSync(file).mode & 0o777, 0o600);
  assert.equal(existsSync(`${file}.partial`), false);
  assert.notEqual(invoke().status, 0);
  assert.equal(readFileSync(file, 'utf8'), original);

  const failed = join(directory, 'failed.jsonl');
  writeFileSync(`${failed}.partial`, 'preserve', { mode: 0o600 });
  assert.notEqual(
    invoke([...args.slice(0, 2), failed, ...args.slice(3)]).status,
    0,
  );
  assert.equal(existsSync(failed), false);
  assert.equal(readFileSync(`${failed}.partial`, 'utf8'), 'preserve');
  const expired = join(directory, 'expired.jsonl');
  assert.notEqual(
    invoke([...args.slice(0, 2), expired, ...args.slice(3), '--deadline', '1'])
      .status,
    0,
  );
  assert.equal(existsSync(expired), false);
  assert.equal(existsSync(`${expired}.partial`), false);
});
