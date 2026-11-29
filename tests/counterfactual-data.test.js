import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, statSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { deck, newGame, startRound, classify, botAction } from '../src/game.js';
import { imitationExample, observation } from '../research/day/experiment.mjs';
import { features, optionsFor } from '../research/dmc/policy.mjs';
import {
  counterfactualPair,
  generateDataset,
  generateRound,
  pairOptions,
  rolloutBranch,
  sampleRound,
} from '../research/torch/counterfactual-data.mjs';

const cards = deck();
const rank = (value, count = 1) =>
  cards.filter((c) => !c.special && c.rank === value).slice(0, count);
const special = (name) => cards.find((c) => c.special === name);
function playing(hand, seat = 0) {
  const state = startRound(newGame(), cards);
  state.phase = 'play';
  state.turn = seat;
  const rest = cards.filter(
    (c) => !hand.some((own) => own.id === c.id) && !c.special,
  );
  state.hands = Array.from({ length: 6 }, (_, i) =>
    i === seat ? hand : rest.splice(0, 2),
  );
  return state;
}
const options = (state) =>
  optionsFor(observation(state, state.turn), state.turn);
const pairAt = (state, a = 0, b = 1, extra = {}) => {
  const choices = options(state);
  return counterfactualPair({
    state,
    seat: state.turn,
    optionA: choices[a],
    optionB: choices[b],
    roundId: 'synthetic:0',
    ...extra,
  });
};

test('strong undeclared hands still produce a play/pass teacher label', () => {
  const hand = [
    ...[14, 13, 12, 11].flatMap((value) => rank(value, 4)),
    special('dragon'),
    special('phoenix'),
  ];
  const state = playing(hand);
  const original = structuredClone(state);
  assert.equal(botAction(state, 0).type, 'tichu');
  const action = botAction(state, 0, { allowDeclarations: false });
  assert.ok(['play', 'pass'].includes(action.type));
  const expected = imitationExample(state, 0, action, []);
  assert.ok(expected);
  const choices = options(state);
  const pair = pairOptions({
    state,
    seat: 0,
    options: choices,
    pairing: 'teacher-random',
    drawA: 0,
    drawB: 0,
  });
  assert.deepEqual(pair.optionA, choices[expected.index]);
  assert.notDeepEqual(pair.optionA, pair.optionB);
  assert.deepEqual(state, original);
});

test('counterfactual swapping reverses target; identical branches are equal and isolated', () => {
  const state = playing([...rank(7, 2), ...rank(14)]);
  state.hands = [
    state.hands[0],
    rank(9, 2),
    rank(10, 2),
    rank(11, 2),
    rank(12, 2),
    rank(13, 2),
  ];
  state.calls[0] = 100;
  const history = [{ seat: 2, type: 'pass' }];
  const original = structuredClone({ state, history });
  const forward = pairAt(state, 0, 3, { history });
  const reverse = pairAt(state, 3, 0, { history });
  const identical = pairAt(state, 0, 0, { history });
  assert.deepEqual(forward.rowA, reverse.rowB);
  assert.deepEqual(forward.rowB, reverse.rowA);
  assert.notEqual(forward.returnA, forward.returnB);
  assert.equal(forward.returnA, reverse.returnB);
  assert.equal(forward.returnB, reverse.returnA);
  assert.equal(
    forward.returnA - forward.returnB + reverse.returnA - reverse.returnB,
    0,
  );
  assert.equal(identical.returnA - identical.returnB, 0);
  assert.deepEqual({ state, history }, original);
  assert.equal(forward.rowA.length, 221);
});

test('hidden identities do not enter feature rows; terminal reward is acting-team relative', () => {
  for (const seat of [0, 1]) {
    const state = playing([...rank(7, 2), ...rank(14)], seat);
    const modified = structuredClone(state);
    const other = (seat + 1) % 6;
    modified.hands[other] = rank(13, 2);
    const before = pairAt(state),
      after = pairAt(modified);
    assert.deepEqual(before.rowA, after.rowA);
    assert.deepEqual(before.rowB, after.rowB);
    const result = rolloutBranch(state, seat, options(state)[0]);
    assert.equal(
      result.value,
      (result.delta[seat % 2] - result.delta[1 - (seat % 2)]) / 1000,
    );
  }
});

test('real special-card, bomb, wish and finish actions terminate legally', () => {
  const examples = [
    [
      'dog',
      [special('dog'), ...rank(8), ...rank(9)],
      (o) => o.play.kind === 'dog',
    ],
    [
      'dragon',
      [special('dragon'), ...rank(8), ...rank(9)],
      (o) => o.cards.some((c) => c.special === 'dragon'),
    ],
    [
      'phoenix',
      [special('phoenix'), ...rank(8), ...rank(9)],
      (o) => o.cards.some((c) => c.special === 'phoenix'),
    ],
    [
      'mahjong',
      [special('mahjong'), ...rank(8), ...rank(9)],
      (o) => o.cards.some((c) => c.special === 'mahjong'),
    ],
    ['bomb', [...rank(8, 4), ...rank(9)], (o) => o.play.bomb],
  ];
  for (const [name, hand, predicate] of examples) {
    const state = playing(hand);
    const choice = options(state).find(predicate);
    assert.ok(choice, name);
    const result = rolloutBranch(state, 0, choice);
    assert.ok(Number.isFinite(result.value), name);
    assert.ok(result.moves > 1 && result.moves <= 2000, name);
  }
  const wished = playing([...rank(8), ...rank(14)]);
  const top = rank(7)[0];
  wished.top = { ...classify([top]), cards: [top] };
  wished.pile = [top];
  wished.last = 1;
  wished.wish = 8;
  const legal = options(wished);
  assert.ok(legal.every((o) => o.cards.some((c) => c.rank === 8)));
  assert.ok(Number.isFinite(rolloutBranch(wished, 0, legal[0]).value));

  for (const caller of [0, 4]) {
    for (const call of [100, 200]) {
      const state = playing(rank(7, 2));
      state.calls[caller] = call;
      const finish = options(state).find((o) => o.cards.length === 2);
      const result = rolloutBranch(state, 0, finish);
      assert.equal(result.firstOut, 0);
      assert.deepEqual(
        result.callResults.find((item) => item.seat === caller),
        {
          seat: caller,
          call,
          success: caller === 0,
          delta: caller === 0 ? call : -call,
        },
      );
    }
  }
});

test('generation is deterministic, capped per source round and covers all declaration contexts', () => {
  const contexts = new Set();
  for (let seed = 0; seed < 7; seed++) {
    const generated = generateRound({ namespace: 'counterfactual-test', seed });
    assert.ok(generated.length > 0 && generated.length <= 4);
    for (const row of generated) {
      contexts.add(row.scenario);
      assert.equal(row.roundId, `counterfactual-test:${seed}`);
      assert.equal(row.seat, seed % 2);
      assert.ok(row.rowA.every(Number.isFinite));
      assert.ok(row.rowB.every(Number.isFinite));
      if (row.scenario !== 'none') {
        const points = row.scenario.endsWith('large') ? 1 : 0.5;
        const relativeCaller = row.scenario.startsWith('self')
          ? 0
          : row.scenario.startsWith('partner')
            ? 4
            : row.seat === 0
              ? 1
              : 5;
        assert.equal(row.rowA[114 + relativeCaller], points);
      }
    }
  }
  assert.equal(contexts.size, 7);
  assert.deepEqual(
    generateRound({ namespace: 'counterfactual-test', seed: 2 }),
    generateRound({ namespace: 'counterfactual-test', seed: 2 }),
  );
  const rows = [];
  const result = generateDataset(
    { namespace: 'bounded-test', seed: 0, pairs: 7 },
    (row) => rows.push(row),
  );
  assert.equal(result.pairs, 7);
  assert.equal(rows.length, 7);
  const groups = Map.groupBy(rows, (row) => row.roundId);
  assert.ok([...groups.values()].every((group) => group.length <= 4));
  assert.throws(
    () => generateDataset({ namespace: 'test', pairs: 16385 }, () => {}),
    /size/,
  );
  assert.throws(
    () =>
      generateDataset({ namespace: 'test', pairs: 1, deadline: 1 }, () => {}),
    /deadline/,
  );
});

test('CLI publishes private completed data exclusively and refuses overwrite', () => {
  const directory = mkdtempSync(join(tmpdir(), 'six-t-counterfactual-'));
  const file = join(directory, 'data.jsonl');
  const args = [
    'research/torch/counterfactual-data.mjs',
    '--out',
    file,
    '--namespace',
    'cli-test',
    '--pairs',
    '2',
  ];
  const result = spawnSync(process.execPath, args, { encoding: 'utf8' });
  assert.equal(result.status, 0, result.stderr);
  assert.equal(JSON.parse(result.stdout).pairs, 2);
  const original = readFileSync(file, 'utf8');
  assert.equal(original.trim().split('\n').length, 2);
  assert.equal(statSync(file).mode & 0o777, 0o600);
  assert.equal(existsSync(`${file}.partial`), false);
  assert.notEqual(spawnSync(process.execPath, args).status, 0);
  assert.equal(readFileSync(file, 'utf8'), original);
});

test('teacher pairing preserves sampled states, group IDs, draw count and actual teacher rows', () => {
  const namespace = 'matched-teacher-pairs';
  for (const seed of [0, 1, 3]) {
    const { samples, seat, scenario, rng } = sampleRound({ namespace, seed });
    const original = structuredClone(samples);
    const uniform = generateRound({ namespace, seed });
    const focused = generateRound({
      namespace,
      seed,
      pairing: 'teacher-random',
    });
    assert.deepEqual(
      uniform,
      generateRound({ namespace, seed, pairing: 'uniform' }),
    );
    assert.deepEqual(
      focused,
      generateRound({ namespace, seed, pairing: 'teacher-random' }),
    );
    assert.deepEqual(
      focused.map(({ roundId, seat, scenario }) => ({
        roundId,
        seat,
        scenario,
      })),
      uniform.map(({ roundId, seat, scenario }) => ({
        roundId,
        seat,
        scenario,
      })),
    );
    for (const [index, sample] of samples.entries()) {
      const example = imitationExample(
        sample.state,
        seat,
        botAction(sample.state, seat),
        sample.history,
      );
      const teacherRow = example.rows[example.index];
      const drawA = rng(),
        drawB = rng();
      const chosen = pairOptions({
        ...sample,
        seat,
        pairing: 'teacher-random',
        drawA,
        drawB,
      });
      assert.notEqual(chosen.optionA, chosen.optionB);
      assert.deepEqual(
        focused[index],
        counterfactualPair({
          ...sample,
          ...chosen,
          seat,
          scenario,
          roundId: `${namespace}:${seed}`,
        }),
      );
      assert.deepEqual(
        drawA < 0.5 ? focused[index].rowA : focused[index].rowB,
        teacherRow,
      );
      const legacyA = Math.floor(drawA * sample.options.length);
      const legacyB =
        (legacyA + 1 + Math.floor(drawB * (sample.options.length - 1))) %
        sample.options.length;
      const legacy = pairOptions({ ...sample, seat, drawA, drawB });
      assert.equal(legacy.optionA, sample.options[legacyA]);
      assert.equal(legacy.optionB, sample.options[legacyB]);
    }
    assert.deepEqual(samples, original);
  }
  const config = { namespace, seed: 1, pairs: 7 };
  const control = generateDataset(config, () => {});
  const candidate = generateDataset(
    { ...config, pairing: 'teacher-random' },
    () => {},
  );
  assert.match(control.sourceStatesHash, /^[a-f0-9]{64}$/);
  assert.deepEqual(candidate, control);
  const otherState = generateDataset({ ...config, seed: 2 }, () => {});
  assert.notEqual(otherState.sourceStatesHash, control.sourceStatesHash);
});

test('focused pairing canonicalizes Phoenix and preserves teacher-losing returns', () => {
  const state = playing([...rank(7, 2), special('phoenix')]);
  const choices = options(state);
  const selected = pairOptions({
    state,
    seat: 0,
    options: choices,
    pairing: 'teacher-random',
    drawA: 0.1,
    drawB: 0.7,
  });
  const example = imitationExample(state, 0, botAction(state, 0), []);
  assert.ok(selected.optionA.cards.some((card) => card.special === 'phoenix'));
  assert.deepEqual(
    features(observation(state, 0), 0, selected.optionA, []),
    example.rows[example.index],
  );
  assert.notEqual(selected.optionA, selected.optionB);

  const namespace = 'teacher-counterexample',
    seed = 1;
  const { samples, seat } = sampleRound({ namespace, seed });
  const teacher = imitationExample(
    samples[0].state,
    seat,
    botAction(samples[0].state, seat),
    samples[0].history,
  );
  const row = generateRound({ namespace, seed, pairing: 'teacher-random' })[0];
  assert.deepEqual(row.rowA, teacher.rows[teacher.index]);
  assert.ok(
    row.returnA < row.returnB,
    'Real continuation may favor the alternative',
  );
});

test('pairing mode validation and focused CLI retain private, exclusive publication', () => {
  assert.throws(
    () => generateRound({ namespace: 'pairing', seed: 0, pairing: 'unknown' }),
    /pairing/,
  );
  assert.throws(
    () =>
      generateDataset(
        { namespace: 'pairing', pairs: 1, pairing: 'unknown' },
        () => {},
      ),
    /pairing/,
  );
  const state = playing([...rank(7, 2), ...rank(14)]);
  assert.throws(
    () =>
      pairOptions({
        state,
        seat: 0,
        options: options(state),
        drawA: 1,
        drawB: 0,
      }),
    /draws/,
  );
  const directory = mkdtempSync(join(tmpdir(), 'six-t-teacher-pairing-'));
  const file = join(directory, 'data.jsonl');
  const args = [
    'research/torch/counterfactual-data.mjs',
    '--out',
    file,
    '--namespace',
    'pairing-cli',
    '--pairs',
    '2',
    '--pairing',
    'teacher-random',
  ];
  const result = spawnSync(process.execPath, args, { encoding: 'utf8' });
  assert.equal(result.status, 0, result.stderr);
  const rows = readFileSync(file, 'utf8')
    .trim()
    .split('\n')
    .map((line) => JSON.parse(line));
  const expected = [];
  generateDataset(
    { namespace: 'pairing-cli', pairs: 2, pairing: 'teacher-random' },
    (row) => expected.push(row),
  );
  assert.deepEqual(rows, expected);
  assert.equal(statSync(file).mode & 0o777, 0o600);
  assert.notEqual(spawnSync(process.execPath, args).status, 0);
  const invalid = join(directory, 'invalid.jsonl');
  const rejected = spawnSync(process.execPath, [
    ...args.slice(0, 2),
    invalid,
    ...args.slice(3, -1),
    'unknown',
  ]);
  assert.notEqual(rejected.status, 0);
  assert.equal(existsSync(invalid), false);
  assert.equal(existsSync(`${invalid}.partial`), false);
});
