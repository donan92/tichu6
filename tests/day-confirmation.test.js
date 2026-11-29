import test from 'node:test';
import assert from 'node:assert/strict';
import {
  assessCandidate,
  directWinner,
} from '../research/day-program/confirmation-analysis.mjs';

const passing = () => ({
  team: {
    gameWinRate: 0.56,
    gameWinRateInterval: [0.52, 0.6],
    meanMargin: 60,
    meanMarginInterval: [20, 100],
  },
  mixed: {
    gameWinRate: 0.51,
    gameWinRateInterval: [0.46, 0.56],
    meanMargin: 10,
    meanMarginInterval: [-10, 30],
  },
  duo: {
    gameWinRate: 0.52,
    gameWinRateInterval: [0.45, 0.59],
    meanMargin: 20,
    meanMarginInterval: [-10, 50],
  },
  legacyDifference: { mean: -0.02, interval: [-0.05, 0.01] },
});

test('all final statistical gates are required and never authorize release alone', () => {
  assert.deepEqual(assessCandidate(passing()), {
    gates: { primary: true, mixed: true, duo: true, legacy: true },
    statisticallyEligible: true,
    releaseAuthorized: false,
  });
  for (const mutate of [
    (x) => {
      x.team.gameWinRateInterval[0] = 0.5;
    },
    (x) => {
      x.team.meanMarginInterval[0] = 0;
    },
    (x) => {
      x.mixed.gameWinRate = 0.499;
    },
    (x) => {
      x.mixed.gameWinRateInterval[0] = 0.449;
    },
    (x) => {
      x.duo.gameWinRate = 0.499;
    },
    (x) => {
      x.duo.gameWinRateInterval[0] = 0.449;
    },
    (x) => {
      x.legacyDifference.mean = -0.021;
    },
    (x) => {
      x.legacyDifference.interval[0] = -0.051;
    },
  ]) {
    const input = passing();
    mutate(input);
    assert.equal(assessCandidate(input).statisticallyEligible, false);
  }
  const invalid = passing();
  invalid.duo.gameWinRateInterval[0] = NaN;
  assert.throws(() => assessCandidate(invalid));
});

test('direct finalist selection requires both margin and match-win evidence', () => {
  assert.equal(directWinner(passing().team), 0);
  assert.equal(
    directWinner({
      gameWinRateInterval: [0.4, 0.48],
      meanMarginInterval: [-100, -20],
    }),
    1,
  );
  for (const intervals of [
    { gameWinRateInterval: [0.5, 0.6], meanMarginInterval: [20, 100] },
    { gameWinRateInterval: [0.52, 0.6], meanMarginInterval: [-10, 100] },
    { gameWinRateInterval: [0.4, 0.48], meanMarginInterval: [-100, 0] },
  ])
    assert.equal(directWinner(intervals), null);
});
