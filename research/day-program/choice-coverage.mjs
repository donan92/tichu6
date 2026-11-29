import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { createHash } from 'node:crypto';
import { gunzipSync } from 'node:zlib';

const root = resolve(process.argv[2]);
const read = (name) => readFileSync(resolve(root, name));
const hash = (bytes) => createHash('sha256').update(bytes).digest('hex');
const manifestBytes = read('manifest.json');
const manifest = JSON.parse(manifestBytes);
const audit = JSON.parse(read('audit.json'));
assert.equal(manifest.status, 'complete');
assert.equal(manifest.featureVersion, 'day-choice-public-v1');
assert.equal(manifest.featureCount, 401);
assert.equal(audit.passed, true);
assert.equal(audit.manifestSHA256, hash(manifestBytes));
const kinds = [
  'single',
  'pair',
  'triple',
  'fullhouse',
  'straight',
  'pairs',
  'bomb',
  'dog',
  'pass',
];
const report = {
  scope:
    'Descriptive sampled-choice coverage, not coverage of all legal hands/actions or human play',
  manifestSHA256: hash(manifestBytes),
  games: 0,
  choices: 0,
  rows: 0,
  categories: {},
  rounds: {},
  mixtures: {},
  handSizes: {},
  calls: {},
  actionRows: {},
  choiceHasAction: {},
  outcomes: { allTied: 0, alternativeBetter: 0, alternativeWorse: 0 },
};
const add = (counter, key) => {
  counter[key] = (counter[key] ?? 0) + 1;
};
let oracleAdvantage = 0;
for (const shard of manifest.shards) {
  const raw = read(shard.filename);
  assert.equal(hash(raw), shard.sha256);
  for (const game of JSON.parse(gunzipSync(raw))) {
    report.games++;
    for (const sample of game.samples) {
      const first = sample.rows[0];
      assert.equal(first.length, 401);
      assert.equal(sample.rows.length, sample.outcomes.length);
      report.choices++;
      report.rows += sample.rows.length;
      add(report.categories, sample.category);
      add(report.rounds, sample.round);
      add(report.mixtures, sample.mixture);
      const hand = first[257] * 18;
      assert.ok(
        Math.abs(hand - Math.round(hand)) < 1e-6 && hand >= 1 && hand <= 18,
      );
      add(report.handSizes, Math.round(hand));
      const calls = first.slice(263, 269);
      assert.ok(calls.every((value) => [0, 0.5, 1].includes(value)));
      for (const [name, seats] of Object.entries({
        own: [0],
        teammate: [2, 4],
        opponent: [1, 3, 5],
      }))
        for (const [kind, value] of [
          ['small', 0.5],
          ['large', 1],
        ])
          if (seats.some((seat) => calls[seat] === value))
            add(report.calls, `${name}.${kind}`);
      if (!calls.some(Boolean)) add(report.calls, 'none');
      const present = new Set();
      for (const row of sample.rows) {
        assert.deepEqual(row.slice(263, 269), calls);
        const oneHot = row.slice(244, 253);
        assert.equal(
          oneHot.reduce((sum, value) => sum + value, 0),
          1,
        );
        assert.ok(oneHot.every((value) => value === 0 || value === 1));
        const kind = kinds[oneHot.indexOf(1)];
        add(report.actionRows, kind);
        present.add(kind);
      }
      for (const kind of present) add(report.choiceHasAction, kind);
      const margins = sample.outcomes.map((outcome) => outcome.margin);
      assert.ok(margins.every(Number.isFinite));
      if (margins.every((value) => value === margins[0]))
        report.outcomes.allTied++;
      if (margins.slice(1).some((value) => value > margins[0]))
        report.outcomes.alternativeBetter++;
      if (margins.slice(1).some((value) => value < margins[0]))
        report.outcomes.alternativeWorse++;
      oracleAdvantage += Math.max(...margins) - margins[0];
    }
  }
}
assert.equal(report.games, manifest.games);
assert.equal(report.choices, manifest.samples);
assert.equal(report.rows, manifest.rows);
report.sampledOracleRoundMargin = oracleAdvantage / report.choices;
report.limitations = [
  'Choices within a game are correlated; counts are not independent sample sizes',
  'Call-role counts overlap; a choice can contain calls from several roles',
  'Only 2–4 sampled alternatives per choice, with deterministic reference continuation',
  'Oracle round-margin advantage uses hidden simulator outcomes and is not achievable policy performance',
];
writeFileSync(process.argv[3], JSON.stringify(report, null, 2) + '\n', {
  flag: 'wx',
});
console.log(
  JSON.stringify({
    output: process.argv[3],
    games: report.games,
    choices: report.choices,
  }),
);
