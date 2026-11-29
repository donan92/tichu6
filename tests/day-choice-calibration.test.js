import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import {
  screenDecision,
  replicationDecision,
  analyzeCalibration,
} from '../research/day-program/choice-calibration-analysis.mjs';

function screen() {
  const rows = [10, 10, 0, 5, 20, 40].map((threshold, index) => ({
    threshold,
    meanMargin: 10 + index,
    winRate: 0.6,
  }));
  return Object.fromEntries(
    ['team', 'mixed', 'duo'].map((name) => [name, structuredClone(rows)]),
  );
}
function replication() {
  const row = {
    threshold: 5,
    winRate: 0.6,
    changes: [0, 1].map((reference) => ({
      reference,
      margin: { interval: [1, 10] },
      winRate: { interval: [0, 0.02] },
    })),
  };
  return Object.fromEntries(
    ['team', 'mixed', 'duo'].map((name) => [
      name,
      [{}, {}, structuredClone(row)],
    ]),
  );
}
test('choice screening advances only new thresholds that exceed both controls', () => {
  const s = screen();
  assert.equal(screenDecision(s).selectedThreshold, 40);
  s.team[5].meanMargin = s.team[2].meanMargin = 20;
  assert.equal(screenDecision(s).selectedThreshold, 0);
  s.mixed[2].winRate = 0.49;
  assert.equal(screenDecision(s).selectedThreshold, 40);
  s.team[1].meanMargin = 20;
  assert.equal(screenDecision(s).selectedThreshold, null);
  assert.equal(screenDecision(s).releaseAuthorized, false);
});
test('calibration needs positive paired bounds versus parent and unchanged student', () => {
  const s = replication();
  assert.equal(replicationDecision(s).promoted, true);
  s.team[2].changes[1].margin.interval[0] = 0;
  assert.equal(replicationDecision(s).promoted, false);
  s.team[2].changes[1].margin.interval[0] = 1;
  s.team[2].changes[0].margin.interval[0] = -0.001;
  assert.equal(replicationDecision(s).selectedThreshold, null);
});
test('mixed gates preserve exact boundaries and never authorize deployment', () => {
  const s = replication();
  s.mixed[2].changes[0].winRate.interval[0] = -0.03;
  s.duo[2].changes[0].winRate.interval[0] = -0.05;
  assert.equal(replicationDecision(s).promoted, true);
  s.mixed[2].changes[0].winRate.interval[0] = -0.030001;
  assert.equal(replicationDecision(s).promoted, false);
  s.mixed[2].changes[0].winRate.interval[0] = 0;
  s.duo[2].winRate = 0.4999;
  assert.equal(replicationDecision(s).promoted, false);
  assert.equal(replicationDecision(s).releaseAuthorized, false);
});
test('calibration analysis rejects incomplete or unknown studies before reading outcomes', () => {
  const root = mkdtempSync(join(tmpdir(), 'tichu-choice-calibration-'));
  try {
    writeFileSync(
      join(root, 'status.json'),
      JSON.stringify({ status: 'running' }),
    );
    writeFileSync(
      join(root, 'manifest.json'),
      JSON.stringify({ stage: 'screen' }),
    );
    assert.throws(() => analyzeCalibration(root, root));
    writeFileSync(
      join(root, 'status.json'),
      JSON.stringify({ status: 'complete' }),
    );
    writeFileSync(
      join(root, 'manifest.json'),
      JSON.stringify({ stage: 'final' }),
    );
    assert.throws(() => analyzeCalibration(root, root));
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
