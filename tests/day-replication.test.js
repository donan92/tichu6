import test from 'node:test';
import assert from 'node:assert/strict';
import {
  mkdtempSync,
  readFileSync,
  writeFileSync,
  rmSync,
  mkdirSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { resolve } from 'node:path';
import { createHash } from 'node:crypto';
import {
  replicationIndices,
  replicationDecision,
  analyzeReplication,
  REPLICATION_SCENARIOS,
  REPLICATION_BOOTSTRAP,
} from '../research/day-program/replication-analysis.mjs';

function report() {
  return {
    scenarios: Object.fromEntries(
      Object.keys(REPLICATION_SCENARIOS).map((name) => [
        name,
        {
          candidates: Array.from({ length: 20 }, (_, index) => ({
            index,
            statistics: {
              meanMargin: index === 16 ? 100 : 80,
              positiveMarginRate: 0.6,
            },
          })),
        },
      ]),
    ),
  };
}

test('replication selection keeps fixed references, one positive snapshot and stable ties', () => {
  const source = report();
  assert.deepEqual(replicationIndices(source), [16, 17, 18, 19]);
  source.scenarios.team.candidates[1].statistics.meanMargin = 120;
  source.scenarios.team.candidates[2].statistics.meanMargin = 120;
  source.scenarios.team.candidates[3].statistics.meanMargin = 140;
  source.scenarios.mixed.candidates[3].statistics.positiveMarginRate = 0.49;
  assert.deepEqual(replicationIndices(source), [16, 17, 18, 19, 1]);
  source.scenarios.duo.candidates[1].statistics.positiveMarginRate = 0.49;
  assert.deepEqual(replicationIndices(source), [16, 17, 18, 19, 2]);
  source.scenarios.team.candidates[0].statistics.meanMargin = NaN;
  assert.throws(() => replicationIndices(source));
});

test('replication needs positive paired team bound and mixed compatibility, never releases', () => {
  const indices = [16, 17, 18, 19, 2];
  const scenarios = Object.fromEntries(
    ['team', 'mixed', 'duo'].map((name) => [
      name,
      indices.map(() => ({
        meanMargin: 100,
        winRate: 0.6,
        change: {
          margin: { interval: [-1, 20] },
          winRate: { interval: [-0.02, 0.02] },
        },
      })),
    ]),
  );
  assert.equal(
    replicationDecision(scenarios, indices).selectedExpandedIndex,
    16,
  );
  scenarios.team[1].change.margin.interval[0] = 0.01;
  scenarios.team[4].change.margin.interval[0] = 0.01;
  assert.equal(
    replicationDecision(scenarios, indices).selectedExpandedIndex,
    2,
  );
  scenarios.mixed[4].change.winRate.interval[0] = -0.03001;
  assert.equal(
    replicationDecision(scenarios, indices).selectedExpandedIndex,
    17,
  );
  scenarios.duo[1].winRate = 0.499;
  assert.deepEqual(replicationDecision(scenarios, indices), {
    selectedIndex: 0,
    selectedExpandedIndex: 16,
    eligibleChallengers: [],
    releaseAuthorized: false,
  });
});

test('complete synthetic replication verifies chunks, totals, artifact binding and actual confidence', () => {
  const root = mkdtempSync(resolve(tmpdir(), 'tichu-replication-'));
  const runtime = resolve(root, 'runtime');
  mkdirSync(runtime);
  const write = (name, value) => {
    const path = resolve(root, name);
    writeFileSync(path, JSON.stringify(value));
    return path;
  };
  const hash = (path) =>
    createHash('sha256').update(readFileSync(path)).digest('hex');
  try {
    const source = write('source.json', report());
    const models = Array.from({ length: 20 }, (_, index) => ({
      kind: 'neural',
      path: write(`model-${index}.json`, { fixture: index }),
    }));
    const prior = write('prior.json', { models });
    const sourceReport = report();
    sourceReport.sourceManifestSHA256 = hash(prior);
    write('source.json', sourceReport);
    const selected = [16, 17, 18, 19];
    const manifest = {
      sources: {},
      artifacts: Object.fromEntries(
        [source, prior, ...selected.map((i) => models[i].path)].map((path) => [
          path,
          hash(path),
        ]),
      ),
      models: selected.map((i) => models[i]),
      sourceIndices: selected,
      selectionReport: source,
      expandedManifest: prior,
      scenarios: REPLICATION_SCENARIOS,
      bootstrap: REPLICATION_BOOTSTRAP,
      namespace: 'day-development-replication-20261129-v1',
    };
    const state = { status: 'complete', completed: [] };
    for (const [name, [count, mode]] of Object.entries(REPLICATION_SCENARIOS)) {
      for (let index = 0; index < 4; index++) {
        const pairs = Array.from({ length: count }, (_, pair) => ({
          pair,
          results: [0, 1].map((side) => ({
            margin: index === 0 ? 10 : 20,
            win: 1,
            rounds: mode === 'match' ? 7 : 1,
            moves: 100,
            ...(mode === 'round'
              ? {
                  declaration: {
                    kind: name,
                    seat: pair % 6,
                    callerOnCandidateTeam: pair % 2 === side,
                    successful: true,
                  },
                }
              : {}),
          })),
        }));
        const summary = {
          meanMargin: index === 0 ? 10 : 20,
          winRate: 1,
          pairs: count,
          rounds: count * 2 * (mode === 'match' ? 7 : 1),
          moves: count * 200,
        };
        write(`${name}-${index}.json`, {
          model: manifest.models[index],
          mode,
          report: summary,
          pairs,
        });
        for (let start = 0; start < count; start += 128)
          write(`${name}-${index}-${String(start).padStart(4, '0')}.json`, {
            pairs: pairs.slice(start, start + 128),
          });
        state.completed.push({
          scenario: name,
          model: index,
          mode,
          ...summary,
        });
      }
    }
    write('manifest.json', manifest);
    write('status.json', state);
    const result = analyzeReplication(root, runtime);
    assert.equal(result.decision.selectedExpandedIndex, 17);
    assert.equal(result.decision.releaseAuthorized, false);
    assert.equal(result.bootstrap.confidence, 0.9875);
    assert.deepEqual(result.scenarios.team[1].change.margin.interval, [10, 10]);
    assert.equal(result.scenarios.small[0].unit, 'forced-call-round');
    assert.equal(result.scenarios.small[0].winRate, undefined);
    assert.equal(result.scenarios.small[0].positiveMarginRate, 1);
    const chunkPath = resolve(root, 'team-0-0000.json');
    const chunk = JSON.parse(readFileSync(chunkPath));
    chunk.pairs[0].results[0].margin = 11;
    write('team-0-0000.json', chunk);
    assert.throws(() => analyzeReplication(root, runtime), /Chunk\/aggregate/);
    write('status.json', { ...state, status: 'running' });
    assert.throws(() => analyzeReplication(root, runtime), /Incomplete/);
    write('status.json', state);
    delete manifest.artifacts[source];
    write('manifest.json', manifest);
    assert.throws(() => analyzeReplication(root, runtime), /Required input/);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
