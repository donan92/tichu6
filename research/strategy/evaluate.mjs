import { mkdirSync, writeFileSync, appendFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { randomUUID } from 'node:crypto';
import { setImmediate as yieldTurn } from 'node:timers/promises';
import { act, newGame, startRound, team } from '../../src/game.js';
import { deal, opponents, atomic, hashFile } from '../day/experiment.mjs';
import { pairedStatistics } from '../bots/paired-statistics.mjs';
import { teamStrategy } from './policy.mjs';
const [output, requested = '256'] = process.argv.slice(2),
  pairs = Number(requested);
if (!output || !Number.isSafeInteger(pairs) || pairs < 2 || pairs > 1000)
  throw Error('Usage: evaluate.mjs new-output-dir [pairs 2..1000]');
const out = resolve(output);
mkdirSync(out, { mode: 0o700 });
const manifest = {
  namespace: `user-team-strategy-v1-${randomUUID()}`,
  pairs,
  opponents: ['production', 'baseline', 'calls'],
  unit: 'team-margin-per-round',
  sources: Object.fromEntries(
    [
      'src/game.js',
      'src/bot-structure.js',
      'research/strategy/policy.mjs',
      'research/strategy/evaluate.mjs',
    ].map((p) => [p, hashFile(p)]),
  ),
  startedAt: new Date().toISOString(),
  note: 'One fixed candidate; mirrored decks, no tuning on this run; not a deployment gate by itself.',
};
writeFileSync(resolve(out, 'manifest.json'), JSON.stringify(manifest, null, 2));
const status = {
  status: 'running',
  pid: process.pid,
  completedPairs: 0,
  errors: 0,
  reports: [],
};
const play = (opponent, seed, candidateTeam) => {
  let s = startRound(
    newGame(),
    deal(manifest.namespace + ':' + opponent, seed),
  );
  const history = [];
  let moves = 0;
  while (!['roundEnd', 'matchEnd'].includes(s.phase)) {
    if (++moves > 2000) throw Error('Move bound exceeded');
    const seat =
      s.phase === 'grand'
        ? s.ready.findIndex((v) => !v)
        : s.phase === 'exchange'
          ? s.exchanges.findIndex((v) => !v)
          : s.phase === 'trick'
            ? s.last
            : s.turn;
    const action =
      team(seat) === candidateTeam
        ? teamStrategy(s, seat, history)
        : opponents[opponent](s, seat);
    const before = s;
    s = act(s, seat, action);
    if (action.type === 'play')
      history.push({
        type: 'play',
        seat,
        cards: action.ids.map((id) => {
          const c = before.hands[seat].find((c) => c.id === id);
          return {
            rank: c.rank,
            suit: c.suit,
            ...(c.special ? { special: c.special } : {}),
          };
        }),
      });
    if (action.type === 'pass')
      history.push({
        type: 'pass',
        seat,
        top: {
          kind: before.top.kind,
          size: before.top.size,
          power: before.top.power,
        },
        last: before.last,
      });
    if (history.length > 128) history.shift();
  }
  return { margin: s.delta[candidateTeam] - s.delta[1 - candidateTeam], moves };
};
try {
  for (const opponent of manifest.opponents) {
    const results = [];
    const started = Date.now();
    for (let seed = 0; seed < pairs; seed++) {
      const games = [0, 1].map((t) => play(opponent, seed, t));
      const margins = games.map((g) => g.margin);
      results.push(margins);
      appendFileSync(
        resolve(out, 'pairs.jsonl'),
        JSON.stringify({
          opponent,
          seed,
          margins,
          moves: games.map((g) => g.moves),
        }) + '\n',
        { mode: 0o600 },
      );
      status.completedPairs++;
      status.opponent = opponent;
      status.updatedAt = new Date().toISOString();
      atomic(resolve(out, 'status.json'), status);
      await yieldTurn();
    }
    status.reports.push({
      opponent,
      ...pairedStatistics(results, { resamples: 2000 }),
      elapsedSeconds: (Date.now() - started) / 1000,
    });
  }
  status.status = 'complete';
  atomic(resolve(out, 'report.json'), { manifest, ...status });
} catch (error) {
  status.status = 'failed';
  status.errors++;
  status.error = String(error);
  process.exitCode = 1;
}
status.finishedAt = new Date().toISOString();
atomic(resolve(out, 'status.json'), status);
