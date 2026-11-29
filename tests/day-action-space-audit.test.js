import test from 'node:test';
import assert from 'node:assert/strict';
import { botAction, act } from '../src/game.js';
import { simulatePair } from '../research/day-program/simulation.mjs';
import {
  auditActionSpace,
  inspectChoiceBoundary,
} from '../research/day-program/action-space-audit.mjs';

test('choice-boundary audit measures unreachable pass/card choices without changing actual play', () => {
  let legalPass = 0,
    omittedPass = 0,
    cardPass = 0,
    inspected = 0;
  const request = {
    namespace: 'unit-choice-boundary',
    pair: 1,
    fastHistory: true,
  };
  const expected = simulatePair({ ...request, actionForCandidate: botAction });
  const actual = simulatePair({
    ...request,
    actionForCandidate(state, seat, options) {
      const action = botAction(state, seat, options);
      const before = structuredClone(state);
      const count = inspectChoiceBoundary(state, seat, action, options);
      assert.deepEqual(state, before);
      if (count) {
        inspected++;
        legalPass += count.legalPass;
        omittedPass += count.chooserWithLegalPassOmitted;
        cardPass += count.passWithLegalCardAlternative;
        if (count.legalPass)
          assert.doesNotThrow(() => act(state, seat, { type: 'pass' }));
        assert.ok(count.learnedMultipleChoice <= count.chooserInvoked);
        assert.ok(count.chooserWithLegalPassOmitted <= count.legalPass);
        assert.ok(count.forcedFinishingPlay + count.chooserInvoked <= 1);
      }
      return action;
    },
  });
  assert.deepEqual(actual, expected);
  assert.ok(inspected > 0 && legalPass > 0 && omittedPass > 0 && cardPass > 0);
});

test('engineering audit keeps forced declaration rounds separate and bounds its work', () => {
  const report = auditActionSpace(botAction, 2);
  assert.deepEqual(Object.keys(report.scenarios), [
    'natural',
    'small',
    'large',
  ]);
  for (const scenario of Object.values(report.scenarios)) {
    assert.equal(scenario.rounds, 4);
    assert.ok(scenario.counts.playDecisions > 0);
    assert.ok(
      scenario.counts.learnedMultipleChoice <= scenario.counts.playDecisions,
    );
  }
  assert.throws(() => auditActionSpace(botAction, 0));
  assert.throws(() => auditActionSpace(botAction, 129));
});
