// One frozen candidate; no learning, live requests, or sealed neural evaluation sets.
import {
  mkdirSync,
  writeFileSync,
  appendFileSync,
  readFileSync,
} from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { randomUUID, createHash } from 'node:crypto';
import { setImmediate as yieldTurn } from 'node:timers/promises';
import { deal } from '../day/experiment.mjs';
import { pairedStatistics } from '../bots/paired-statistics.mjs';
const [beforePath, afterPath, output] = process.argv.slice(2);
if (!beforePath || !afterPath || !output)
  throw Error('Usage: evaluate.mjs before/game.js after/game.js new-output');
const before = await import(pathToFileURL(resolve(beforePath)));
const after = await import(pathToFileURL(resolve(afterPath)));
const out = resolve(output);
mkdirSync(out, { mode: 0o700 });
const manifest = {
  namespace: `bomb-timing-${randomUUID()}`,
  sourceHashes: Object.fromEntries(
    [
      beforePath,
      afterPath,
      'src/bot-structure.js',
      'src/bot-declaration.js',
      'research/bomb-timing/evaluate.mjs',
    ].map((p) => [
      p,
      createHash('sha256').update(readFileSync(p)).digest('hex'),
    ]),
  ),
  conditions: [
    { kind: 'round', seats: 3, pairs: 512 },
    { kind: 'round', seats: 1, pairs: 256 },
    { kind: 'round', seats: 2, pairs: 256 },
    { kind: 'match', seats: 3, pairs: 128 },
  ],
  startedAt: new Date().toISOString(),
  note: 'Fixed bomb-permission change; matched team assignments; no tuning or automatic deployment.',
};
writeFileSync(resolve(out, 'manifest.json'), JSON.stringify(manifest, null, 2));
const status = {
  status: 'running',
  pid: process.pid,
  completedPairs: 0,
  rounds: 0,
  errors: 0,
  reports: [],
};
const save = () =>
  writeFileSync(
    resolve(out, 'status.json'),
    JSON.stringify({ ...status, updatedAt: new Date().toISOString() }, null, 2),
  );
function run(condition, seed, candidateTeam, metrics) {
  let s = after.newGame();
  const times = [];
  let rounds = 0;
  do {
    s = after.startRound(
      s,
      deal(
        `${manifest.namespace}:${condition.kind}:${condition.seats}:${seed}`,
        rounds++,
      ),
    );
    if (rounds > 200) throw Error('Match round bound');
    let moves = 0;
    while (!['roundEnd', 'matchEnd'].includes(s.phase)) {
      if (++moves > 2000) throw Error('Round move bound');
      const seat =
        s.phase === 'grand'
          ? s.ready.findIndex((v) => !v)
          : s.phase === 'exchange'
            ? s.exchanges.findIndex((v) => !v)
            : s.phase === 'trick'
              ? s.last
              : s.turn;
      const candidate =
        after.team(seat) === candidateTeam &&
        Math.floor(seat / 2) < condition.seats;
      const start = performance.now();
      const action = (candidate ? after : before).botAction(s, seat);
      if (candidate) times.push(performance.now() - start);
      const who = candidate ? 'candidate' : 'before';
      if (action.type === 'play') {
        metrics[who].plays++;
        const p = after.classify(
          s.hands[seat].filter((c) => action.ids.includes(c.id)),
          s.top,
        );
        if (p.bomb) {
          metrics[who].bombs++;
          if (s.top && after.team(s.last) !== after.team(seat))
            metrics[who].responseBombs++;
        }
      }
      s = after.act(s, seat, action);
    }
    status.rounds++;
  } while (condition.kind === 'match' && s.phase !== 'matchEnd');
  times.sort((a, b) => a - b);
  return {
    margin: s.scores[candidateTeam] - s.scores[1 - candidateTeam],
    rounds,
    maxDecisionMs: times.at(-1),
    p95DecisionMs: times[Math.floor(times.length * 0.95)],
  };
}
try {
  for (const condition of manifest.conditions) {
    const pairs = [],
      timings = [],
      metrics = Object.fromEntries(
        ['candidate', 'before'].map((k) => [
          k,
          { plays: 0, bombs: 0, responseBombs: 0 },
        ]),
      );
    status.condition = condition;
    for (let seed = 0; seed < condition.pairs; seed++) {
      const games = [0, 1].map((t) => run(condition, seed, t, metrics));
      pairs.push(games.map((g) => g.margin));
      timings.push(...games.map((g) => g.p95DecisionMs));
      appendFileSync(
        resolve(out, 'pairs.jsonl'),
        JSON.stringify({ condition, seed, games }) + '\n',
        { mode: 0o600 },
      );
      status.completedPairs++;
      save();
      await yieldTurn();
    }
    status.reports.push({
      ...condition,
      ...pairedStatistics(pairs),
      metrics,
      meanGameP95DecisionMs:
        timings.reduce((a, b) => a + b, 0) / timings.length,
    });
    save();
  }
  status.status = 'complete';
  writeFileSync(
    resolve(out, 'report.json'),
    JSON.stringify({ manifest, ...status }, null, 2),
  );
} catch (error) {
  status.status = 'failed';
  status.errors++;
  status.error = String(error);
  process.exitCode = 1;
}
save();
