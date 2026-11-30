import test from 'node:test';
import assert from 'node:assert/strict';
import { summarize } from '../research/local/report.mjs';
const pairs = (margin) =>
  Array.from({ length: 4 }, (_, pair) => ({
    pair,
    results: [margin, margin].map((margin) => ({
      margin,
      win: Number(margin > 0),
    })),
  }));
test('smoke results cannot recommend promotion and incomplete pairs fail closed', () => {
  const good = { candidate: pairs(100), reference: pairs(100) };
  const manifest = { profile: 'smoke', pairs: 4, seed: 42 };
  assert.equal(
    summarize(manifest, { team: good, mixed: good, duo: good })
      .eligibleForReview,
    false,
  );
  assert.throws(() =>
    summarize(manifest, {
      team: { ...good, candidate: [] },
      mixed: good,
      duo: good,
    }),
  );
});
test('mixed compatibility compares like-for-like reference instead of demanding 50 percent', () => {
  const team = { candidate: pairs(100), reference: pairs(-100) };
  const mixed = { candidate: pairs(-100), reference: pairs(-100) };
  const report = summarize(
    { profile: 'full', pairs: 4, seed: 42 },
    { team, mixed, duo: mixed },
  );
  assert.equal(report.statistics.mixed.winRateChange, 0);
  assert.equal(report.eligibleForReview, false); // Too few pairs even with a forged full label.
  assert.equal(report.deploymentAuthorized, false);
  const regressed = { candidate: pairs(-100), reference: pairs(100) };
  assert.equal(
    summarize(
      { profile: 'full', pairs: 4, seed: 42 },
      { team, mixed: regressed, duo: mixed },
    ).eligibleForReview,
    false,
  );
});
