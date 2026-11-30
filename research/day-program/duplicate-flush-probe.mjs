// Engineering coverage only: two physical copies of every suited run card.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import {
  act,
  deck,
  legalPlays,
  newGame,
  partners,
  startRound,
} from '../../src/game.js';
import { botPolicy, botPolicySpecification } from '../../src/bot-policy.ts';
import { packNetwork } from '../../scripts/pack-bot-network.mjs';

assert.equal(
  process.argv.length,
  4,
  'Usage: duplicate-flush-probe.mjs day-root output',
);
const root = resolve(process.argv[2]);
const read = (path) => JSON.parse(readFileSync(path));
const hash = (path) =>
  createHash('sha256').update(readFileSync(path)).digest('hex');
const original = resolve(root, 'runtime-choice-calibration');
const manifest = read(
  resolve(root, 'choice-calibration/replicate/manifest.json'),
);
const receipt = read(resolve(root, 'choice-calibration/exit-receipt.json'));
assert.equal(receipt.verifiedSession, 19227);
assert.equal(receipt.exitCode, 0);
assert.equal(
  hash(resolve(root, 'choice-calibration/replicate/manifest.json')),
  receipt.stages.replicate['manifest.json'],
);
const model = manifest.models[2];
assert.equal(hash(model.path), manifest.artifacts[model.path]);
assert.deepEqual(
  botPolicySpecification.packed,
  packNetwork(read(model.path)).artifact,
);
assert.deepEqual(botPolicySpecification.parameters, model.parameters);
assert.equal(botPolicySpecification.threshold, model.threshold);
assert.deepEqual(botPolicySpecification.declarations, model.declarations);
const appSources = read(
  resolve(root, 'student5-application-do-preflight/manifest.json'),
).sources;
function verifySources() {
  for (const [path, digest] of Object.entries(manifest.sources))
    assert.equal(
      hash(resolve(original, path)),
      digest,
      'Frozen oracle changed',
    );
  for (const [path, digest] of Object.entries(appSources))
    assert.equal(hash(resolve(path)), digest, 'Application candidate changed');
}
verifySources();
const { neuralPolicy } = await import(
  pathToFileURL(resolve(original, 'research/day-program/neural-policy.js'))
);
const oracle = neuralPolicy(
  read(model.path),
  model.parameters,
  model.threshold,
  model.declarations,
);
const cards = deck();
const rows = [];
const begun = performance.now();
for (let start = 2; start <= 7; start++)
  for (let suit = 0; suit < 4; suit++) {
    const selected = cards.filter(
      (card) =>
        card.special === 'mahjong' ||
        card.special === 'phoenix' ||
        (card.suit === suit && card.rank >= start && card.rank < start + 8),
    );
    assert.equal(selected.length, 18);
    const ids = new Set(selected.map((c) => c.id));
    const rest = cards.filter((c) => !ids.has(c.id));
    for (let seat = 0; seat < 6; seat++) {
      assert.ok(
        performance.now() - begun < 300000,
        'Engineering deadline exceeded',
      );
      const hands = Array.from({ length: 6 }, (_, i) =>
        i === seat
          ? selected
          : rest.slice(
              (i < seat ? i : i - 1) * 18,
              (i < seat ? i + 1 : i) * 18,
            ),
      );
      const dealt = hands.map((hand, i) => [
        ...hand.slice(2),
        hands[partners(i)[0]][0],
        hands[partners(i)[1]][1],
      ]);
      let state = startRound(newGame(), dealt.flat());
      for (let i = 0; i < 6; i++)
        state = act(state, i, { type: 'grand', call: false });
      for (let i = 0; i < 6; i++)
        state = act(state, i, {
          type: 'exchange',
          ids: [hands[partners(i)[0]][0].id, hands[partners(i)[1]][1].id],
        });
      assert.equal(state.turn, seat);
      assert.deepEqual(new Set(state.hands[seat].map((c) => c.id)), ids);
      assert.equal(new Set(state.hands.flat().map((c) => c.id)).size, 108);
      const before = structuredClone(state);
      let at = performance.now();
      const expected = oracle(state, seat, { allowDeclarations: false });
      const oracleMs = performance.now() - at;
      at = performance.now();
      const actual = botPolicy.action(state, seat, {
        allowDeclarations: false,
      });
      const applicationMs = performance.now() - at;
      assert.deepEqual(
        actual,
        expected,
        'Optimized application changed choice',
      );
      assert.deepEqual(state, before, 'Policy mutated state');
      const next = act(state, seat, actual);
      assert.equal(next.revision, state.revision + 1);
      rows.push({
        start,
        suit,
        seat,
        legalOptions: legalPlays(state.hands[seat]).length,
        oracleMs,
        applicationMs,
        actionType: actual.type,
      });
    }
  }
verifySources();
assert.equal(rows.length, 144);
const times = rows.map((r) => r.applicationMs).sort((a, b) => a - b);
const report = {
  purpose:
    'Duplicate suited-run engineering, not strength or Worker billing evidence',
  policyVersion: botPolicy.version,
  modelSHA256: hash(model.path),
  fixtures: rows.length,
  appSources,
  elapsedMs: performance.now() - begun,
  applicationMs: {
    p50: times[Math.floor(times.length * 0.5)],
    p95: times[Math.floor(times.length * 0.95)],
    max: times.at(-1),
  },
  minimumLegalOptions: Math.min(...rows.map((r) => r.legalOptions)),
  maximumLegalOptions: Math.max(...rows.map((r) => r.legalOptions)),
  rows,
  passed: true,
  releaseAuthorized: false,
};
writeFileSync(process.argv[3], JSON.stringify(report, null, 2) + '\n', {
  flag: 'wx',
});
console.log(
  JSON.stringify({ ...report, appSources: undefined, rows: undefined }),
);
