import test from 'node:test';
import assert from 'node:assert/strict';
import { generateImitationDataset } from '../research/torch/imitation-data.mjs';
import { generateStructureDataset } from '../research/torch/structure-data.mjs';
import {
  structureValue,
  STRUCTURE_SCHEMA,
} from '../research/torch/structure-feature.mjs';

test('structure dataset preserves every original source group, option and teacher', () => {
  const config = {
    namespace: 'structure-data-regression',
    groups: 28,
    seed: 0,
  };
  const base = [],
    enhanced = [];
  const original = generateImitationDataset(config, (group) =>
    base.push(group),
  );
  const summary = generateStructureDataset(config, (group) =>
    enhanced.push(group),
  );
  assert.equal(summary.sourceStatesHash, original.sourceStatesHash);
  assert.equal(summary.groups, original.groups);
  assert.equal(summary.duplicatesCollapsed, original.duplicatesCollapsed);
  assert.deepEqual(summary.scenarios, original.scenarios);
  assert.equal(summary.featureSchema, STRUCTURE_SCHEMA);
  assert.equal(summary.featureCount, 222);
  assert.equal(enhanced.length, base.length);
  for (const [i, group] of enhanced.entries()) {
    assert.deepEqual(
      { ...group, rows: group.rows.map((r) => r.slice(0, 221)) },
      base[i],
    );
    for (const r of group.rows) {
      assert.equal(r.length, 222);
      assert.equal(r[221], structureValue(r.slice(0, 221)));
      assert.ok(r[221] >= 0 && r[221] <= 1);
    }
  }
});
