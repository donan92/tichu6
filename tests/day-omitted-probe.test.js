import test from 'node:test';
import assert from 'node:assert/strict';
import { act, botAction } from '../src/game.js';
import { simulatePair } from '../research/day-program/simulation.mjs';
import {
  omittedChoices,
  actionForOption,
} from '../research/day-program/omitted-actions.mjs';
import { probeOmittedPair } from '../research/day-program/omitted-probe.mjs';
import { FEATURE_COUNT } from '../research/day-program/neural-features.js';
import { clusteredOpportunity } from '../research/day-program/omitted-analysis.mjs';
import {
  scenarioSizes,
  warmupForPair,
} from '../research/day-program/omitted-config.mjs';

test('residual data contexts cross caller seats and preserve actual earlier-round scoring', () => {
  assert.deepEqual(
    scenarioSizes({
      scenarioPairs: { natural: 8192, small: 1024, large: 1024 },
    }),
    { natural: 8192, small: 1024, large: 1024 },
  );
  assert.throws(() => scenarioSizes({ pairs: 1 }));
  for (let context = 0; context < 8; context++)
    for (let seat = 0; seat < 6; seat++)
      assert.equal(
        warmupForPair({ variedContext: true }, context * 6 + seat),
        context,
      );
  for (const declaration of [null, 'small', 'large']) {
    const args = {
      namespace: 'unit-residual-context',
      pair: 43,
      policy: botAction,
      predict: () => 0,
      declaration,
      warmupRounds: 7,
      audit: true,
    };
    const fast = probeOmittedPair(args),
      direct = probeOmittedPair({ ...args, fastHistory: false });
    // Audit state history is deliberately pruned by the fast path, while all
    // public feature rows, actions and team outcomes must match exactly.
    const strip = (value) =>
      JSON.parse(
        JSON.stringify(value, (key, item) =>
          key === 'state' ? undefined : item,
        ),
      );
    assert.deepEqual(strip(fast), strip(direct));
    assert.ok(
      fast.prefixMoves > 0 && fast.samples.some((s) => s.state.round > 1),
    );
    assert.ok(fast.original.results.every((r) => r.rounds > 1));
    assert.ok(
      fast.samples.some((s) => s.state.scores.some((score) => score !== 0)),
    );
  }
});

test('opportunity statistics cluster whole pairs without treating missing strata as zero events', () => {
  const sample = (changes) => ({
    category: 'pass',
    branches: [0, ...changes].map((margin) => ({ margin })),
  });
  const result = clusteredOpportunity(
    [
      { samples: [sample([20, -10]), sample([-5])] },
      { samples: [] },
      { samples: [sample([0, 30])] },
    ],
    'pass',
    200,
  );
  assert.equal(result.samples, 3);
  assert.equal(result.uniformSamples, 2);
  assert.equal(result.firstAlternativeMeanChange, 5);
  assert.equal(result.uniformOtherMeanChange, 10);
  assert.equal(result.hindsightBestMeanGain, 50 / 3);
  assert.equal(result.anyBetterFraction, 2 / 3);
  assert.equal(result.firstAlternativeWorseFraction, 1 / 3);
  const absent = clusteredOpportunity(
    [{ samples: [] }, { samples: [] }],
    'pass',
    100,
  );
  assert.equal(absent.firstAlternativeMeanChange, null);
  assert.equal(absent.intervals95.firstAlternativeMeanChange, null);
});

test('omitted alternatives preserve actual traces, engine legality, wish and recipient metadata', () => {
  const seen = new Set();
  for (let pair = 0; pair < 12; pair++) {
    const input = {
      namespace: 'unit-omitted-actions',
      pair,
      fastHistory: true,
    };
    const expected = simulatePair({ ...input, actionForCandidate: botAction });
    const actual = simulatePair({
      ...input,
      actionForCandidate(state, seat, options) {
        const action = botAction(state, seat, options),
          before = structuredClone(state);
        const boundary = omittedChoices(state, seat, action, options);
        for (const group of boundary?.groups ?? []) {
          seen.add(group.category);
          for (const alternative of group.alternatives)
            assert.doesNotThrow(() =>
              act(state, seat, actionForOption(state, seat, alternative)),
            );
        }
        assert.deepEqual(state, before);
        return action;
      },
    });
    assert.deepEqual(actual, expected);
  }
  for (const category of [
    'pass-instead',
    'pass-finishing',
    'teammate-yield',
    'bomb-preserved',
    'filtered-bomb',
  ])
    assert.ok(seen.has(category), category);
});

test('counterfactual probe replays reference outcomes and keeps direct/fast histories equivalent', () => {
  for (const declaration of [null, 'small', 'large']) {
    const input = {
      namespace: 'unit-omitted-continuations',
      pair: 4,
      declaration,
      policy: botAction,
      predict: () => 0,
    };
    const fast = probeOmittedPair(input);
    assert.deepEqual(probeOmittedPair({ ...input, fastHistory: false }), fast);
    assert.ok(fast.samples.length > 0 && fast.branchMoves > 0);
    assert.equal(
      new Set(fast.samples.map((s) => `${s.candidateTeam}:${s.category}`)).size,
      fast.samples.length,
    );
    for (const sample of fast.samples) {
      assert.ok(sample.branches.length >= 2 && sample.branches.length <= 3);
      for (const branch of sample.branches) {
        assert.equal(branch.features.length, FEATURE_COUNT);
        assert.ok(branch.features.every(Number.isFinite));
        if (declaration) {
          assert.equal(branch.calls.filter(Boolean).length, 1);
          assert.equal(branch.calls[4], declaration === 'large' ? 200 : 100);
        }
      }
    }
  }
});
