import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';
import { gunzipSync } from 'node:zlib';
import { neuralPolicy, predictor } from './neural-policy.js';
import { probeOmittedPair } from './omitted-probe.mjs';
import { scenarioSizes, warmupForPair, auditPair } from './omitted-config.mjs';

const hash = (raw) => createHash('sha256').update(raw).digest('hex');
const read = (path) => JSON.parse(readFileSync(path));

/** Ratio-of-sums bootstrap: absent strata carry zero count, not zero-valued events. */
export function clusteredOpportunity(pairs, category, resamples = 5000) {
  assert.ok(
    pairs.length >= 2 && Number.isInteger(resamples) && resamples >= 100,
  );
  const groups = pairs.map((pair) =>
    pair.samples.filter((s) => s.category === category),
  );
  const entries = groups.map((samples) => {
    const changes = samples.map((s) =>
      s.branches.slice(1).map((b) => b.margin - s.branches[0].margin),
    );
    const sum = (values) => values.reduce((a, b) => a + b, 0);
    return {
      count: changes.length,
      first: sum(changes.map((x) => x[0])),
      uniform: sum(changes.filter((x) => x.length > 1).map((x) => x[1])),
      uniformCount: changes.filter((x) => x.length > 1).length,
      oracle: sum(changes.map((x) => Math.max(0, ...x))),
      better: changes.filter((x) => Math.max(...x) > 0).length,
      worse: changes.filter((x) => x[0] < 0).length,
    };
  });
  const metrics = (entries) => {
    const sum = (key) => entries.reduce((n, e) => n + e[key], 0);
    const count = sum('count'),
      uniform = sum('uniformCount');
    return {
      samples: count,
      uniformSamples: uniform,
      firstAlternativeMeanChange: count ? sum('first') / count : null,
      uniformOtherMeanChange: uniform ? sum('uniform') / uniform : null,
      hindsightBestMeanGain: count ? sum('oracle') / count : null,
      anyBetterFraction: count ? sum('better') / count : null,
      firstAlternativeWorseFraction: count ? sum('worse') / count : null,
    };
  };
  const result = metrics(entries),
    draws = {};
  for (const key of Object.keys(result).filter(
    (k) => !k.endsWith('Samples') && k !== 'samples',
  ))
    draws[key] = [];
  let seed = 20261129;
  const random = () => {
    seed ^= seed << 13;
    seed ^= seed >>> 17;
    seed ^= seed << 5;
    return (seed >>> 0) / 4294967296;
  };
  for (let i = 0; i < resamples; i++) {
    const sample = metrics(
      entries.map(() => entries[Math.floor(random() * entries.length)]),
    );
    for (const key of Object.keys(draws))
      if (sample[key] != null) draws[key].push(sample[key]);
  }
  const intervals95 = Object.fromEntries(
    Object.entries(draws).map(([key, values]) => {
      values.sort((a, b) => a - b);
      return [
        key,
        values.length
          ? [
              values[Math.floor((values.length - 1) * 0.025)],
              values[Math.ceil((values.length - 1) * 0.975)],
            ]
          : null,
      ];
    }),
  );
  return {
    ...result,
    intervals95,
    bootstrap: { unit: 'whole-mirrored-pair', resamples, seed: 20261129 },
  };
}

export function analyzeOmitted(root) {
  const raw = readFileSync(resolve(root, 'manifest.json')),
    manifest = JSON.parse(raw),
    config = manifest.config;
  assert.equal(manifest.status, 'complete');
  const sizes = scenarioSizes(config);
  assert.equal(
    manifest.completedPairs,
    Object.values(sizes).reduce((a, b) => a + b, 0),
  );
  for (const [name, expected] of Object.entries(manifest.sources))
    assert.equal(hash(readFileSync(resolve(config.runtime, name))), expected);
  assert.equal(hash(readFileSync(config.model)), config.modelSHA256);
  assert.equal(hash(readFileSync(config.reference)), config.referenceSHA256);
  const model = read(config.model),
    policy = neuralPolicy(model, read(config.reference).parameters, 10),
    predict = predictor(model);
  const scenarios = {},
    seen = new Set();
  let totalSamples = 0,
    branchMoves = 0,
    originalMoves = 0,
    prefixMoves = 0,
    replays = 0;
  const deals = new Set();
  for (const scenario of ['natural', 'small', 'large']) {
    const shards = manifest.shards
        .filter((s) => s.scenario === scenario)
        .sort((a, b) => a.start - b.start),
      pairs = [];
    for (const shard of shards) {
      assert.ok(!seen.has(shard.filename));
      seen.add(shard.filename);
      const bytes = readFileSync(resolve(root, shard.filename));
      assert.equal(hash(bytes), shard.sha256);
      assert.equal(bytes.length, shard.bytes);
      const rows = JSON.parse(gunzipSync(bytes));
      assert.equal(rows.length, shard.count);
      assert.equal(shard.start, pairs.length);
      pairs.push(...rows);
    }
    assert.deepEqual(
      pairs.map((p) => p.pair),
      Array.from({ length: sizes[scenario] }, (_, i) => i),
    );
    for (const pair of pairs) {
      assert.equal(pair.declaration, scenario === 'natural' ? null : scenario);
      assert.equal(pair.warmupRounds, warmupForPair(config, pair.pair));
      assert.match(pair.dealSHA256, /^[a-f0-9]{64}$/);
      assert.ok(!deals.has(pair.dealSHA256));
      deals.add(pair.dealSHA256);
      assert.equal(pair.original.results.length, 2);
      const keys = new Set();
      let moves = 0;
      for (const sample of pair.samples) {
        const key = `${sample.candidateTeam}:${sample.category}`;
        assert.ok(!keys.has(key));
        keys.add(key);
        assert.ok(pair.eligible[key] > 0);
        assert.ok(sample.branches.length >= 2 && sample.branches.length <= 3);
        assert.equal(sample.branches[0].label, 'reference');
        assert.equal(
          sample.branches[0].margin,
          pair.original.results[sample.candidateTeam].roundMargin ??
            pair.original.results[sample.candidateTeam].margin,
        );
        for (const branch of sample.branches) {
          assert.ok(Number.isFinite(branch.margin));
          assert.equal(branch.features.length, 401);
          assert.ok(branch.features.every(Number.isFinite));
          moves += branch.moves;
        }
      }
      assert.equal(moves, pair.branchMoves);
      if (auditPair(config, pair.pair)) {
        // JSON normalization reflects the exact persisted representation.
        assert.deepEqual(
          JSON.parse(
            JSON.stringify(
              probeOmittedPair({
                namespace: `${config.namespace}:${scenario}`,
                pair: pair.pair,
                declaration: pair.declaration,
                policy,
                predict,
                audit: true,
                warmupRounds: warmupForPair(config, pair.pair),
              }),
            ),
          ),
          pair,
        );
        replays++;
      }
      totalSamples += pair.samples.length;
      branchMoves += pair.branchMoves;
      originalMoves += pair.original.results.reduce((n, r) => n + r.moves, 0);
      prefixMoves += pair.prefixMoves;
    }
    const categories = [
      ...new Set(pairs.flatMap((p) => p.samples.map((s) => s.category))),
    ].sort();
    scenarios[scenario] = {
      pairs: pairs.length,
      categories: Object.fromEntries(
        categories.map((c) => [c, clusteredOpportunity(pairs, c)]),
      ),
    };
  }
  assert.equal(seen.size, manifest.shards.length);
  assert.equal(totalSamples, manifest.samples);
  assert.equal(branchMoves, manifest.branchMoves);
  assert.equal(originalMoves, manifest.originalMoves);
  assert.equal(prefixMoves, manifest.prefixMoves);
  return {
    purpose:
      'DEVELOPMENT opportunity probe; complete-state hindsight is not a deployable policy',
    passed: true,
    manifestSHA256: hash(raw),
    analysisSHA256: hash(readFileSync(new URL(import.meta.url))),
    modelSHA256: config.modelSHA256,
    threshold: 10,
    scenarios,
    replays,
    totalSamples,
    branchMoves,
    originalMoves,
    prefixMoves,
    elapsedSeconds: (manifest.finishedAt - manifest.startedAt) / 1000,
    peakRss: manifest.peakRss,
    limits: [
      'One reservoir decision per category and candidate side, not frequency-weighted move value',
      'First alternative is the only legal omitted action or the neural top-ranked card; second is a uniformly sampled distinct alternative',
      'Hindsight maxima use complete-state outcomes and are optimistic opportunity estimates, not attainable learned gains',
      'Only one initial round per mirrored game; forced calls have shifted frequencies',
      'No off-turn bombs, learned declarations, exchange changes or recipient/wish optimization',
    ],
  };
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
) {
  const result = analyzeOmitted(resolve(process.argv[2]));
  writeFileSync(process.argv[3], JSON.stringify(result, null, 2) + '\n', {
    flag: 'wx',
  });
  console.log(
    JSON.stringify({ samples: result.totalSamples, replays: result.replays }),
  );
}
