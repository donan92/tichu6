// Read only the validated training partition. Never read held-out human rows.
import { readFileSync } from 'node:fs';
import { classify, beats, legalPlays } from '../../src/game.js';
import { atomic } from './experiment.mjs';
const [input, output] = process.argv.slice(2);
if (!input || !output)
  throw Error('Usage: human-review.mjs train.jsonl report.json');
const rows = readFileSync(input, 'utf8')
  .split('\n')
  .filter(Boolean)
  .map(JSON.parse);
const report = {
  rows: rows.length,
  rounds: new Set(rows.map((r) => r.roundId)).size,
  actionCounts: {},
  checkedPlayAndPass: 0,
  invalidPlayAndPass: 0,
  candidateCovered: 0,
  candidateMissing: 0,
  truncatedRows: 0,
  use: 'Compatibility and opponent-diversity reference only; not gradient training',
  dateLimit:
    'Export has no timestamps; yesterday-only provenance is unverified',
  missingModelInputs: ['current pile', 'complete public action history'],
};
for (const row of rows) {
  const { action, observation: o } = row;
  report.actionCounts[action.type] =
    (report.actionCounts[action.type] || 0) + 1;
  report.truncatedRows += Number(row.truncated);
  if (!['play', 'pass'].includes(action.type)) continue;
  report.checkedPlayAndPass++;
  const required = o.wish ? legalPlays(o.ownHand, o.top, o.wish) : [];
  if (action.type === 'pass') {
    if (o.phase !== 'play' || !o.top || required.length)
      report.invalidPlayAndPass++;
    continue;
  }
  const cards = action.ids.map((id) => o.ownHand.find((c) => c.id === id));
  const p = cards.every(Boolean)
    ? classify(cards, o.top, action.phoenixRank)
    : null;
  if (
    !p ||
    !beats(p, o.top) ||
    (required.length && !cards.some((c) => !c.special && c.rank === o.wish))
  )
    report.invalidPlayAndPass++;
  const options = required.length ? required : legalPlays(o.ownHand, o.top);
  const key = (cs) =>
    cs
      .map((c) => c.id)
      .sort()
      .join(',');
  if (
    options.some((option) => key(option.cards) === key(cards.filter(Boolean)))
  )
    report.candidateCovered++;
  else report.candidateMissing++;
}
atomic(output, report);
console.log(JSON.stringify(report));
