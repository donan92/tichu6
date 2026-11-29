import test from 'node:test';
import assert from 'node:assert/strict';
import {
  recordStrategy,
  strategyMetrics,
} from '../research/torch/strategy-metrics.mjs';

test('strategy diagnostics use own hand, respect finishing and forced responses', () => {
  const hand = [{ id: 'a' }, { id: 'b' }];
  const view = {
    hands: new Proxy([hand], {
      get(target, key) {
        if (key !== '0') throw Error('Opponent hand access');
        return target[key];
      },
    }),
    top: { power: 8 },
    last: 2,
  };
  const pass = { play: { kind: 'pass' }, cards: [] };
  const single = { play: { kind: 'single' }, cards: [hand[0]] };
  const finish = { play: { kind: 'pair' }, cards: hand };
  const m = strategyMetrics();
  recordStrategy(m, view, 0, [pass, single, finish], 1);
  assert.equal(m.overcalledPartner, 1);
  assert.equal(m.missedFinish, 1);
  recordStrategy(m, view, 0, [pass, single, finish], 2);
  assert.equal(m.overcalledPartner, 1);
  assert.equal(m.missedFinish, 1);
  recordStrategy(m, view, 0, [single], 0);
  assert.equal(m.partnerControl, 2);
  assert.equal(m.plays, 3);
  assert.equal(m.playedCards, 4);
});
