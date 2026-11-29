import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import {
  appendFileSync,
  closeSync,
  fsyncSync,
  mkdirSync,
  openSync,
  readFileSync,
  writeFileSync,
} from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  Worker,
  isMainThread,
  parentPort,
  workerData,
} from 'node:worker_threads';
import {
  act,
  botAction,
  deck,
  newGame,
  startRound,
  team,
} from '../../src/game.js';
import { learnedSmallAction } from './model.js';
import { declarationDeal } from '../bots/verify-declarations.mjs';
import { pairedStatistics } from '../bots/paired-statistics.mjs';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const SOURCE_FILES = [
  'src/game.js',
  'src/messages.js',
  'src/bot-structure.js',
  'src/bot-declaration.js',
  'research/bots/verify-declarations.mjs',
  'research/bots/paired-statistics.mjs',
  'research/declaration-integration/model.js',
  'research/declaration-integration/model.json',
  'research/declaration-integration/evaluate.mjs',
  'research/declaration-integration/PLAN.md',
];
const hash = (data) => createHash('sha256').update(data).digest('hex');
const sources = (paths = SOURCE_FILES) =>
  Object.fromEntries(
    paths.map((path) => [path, hash(readFileSync(resolve(ROOT, path)))]),
  );

export function playMatch(
  { namespace, pair, scenario },
  candidateTeam,
  choose = learnedSmallAction,
) {
  let state = newGame(),
    moves = 0,
    calls = [];
  const modelCalls = new Set(),
    trace = createHash('sha256'),
    decks = [];
  while (state.phase !== 'matchEnd') {
    assert.ok(state.round < 80, '80-round bound exceeded');
    const cards = declarationDeal(deck(), namespace, pair, state.round + 1);
    decks.push(hash(JSON.stringify(cards.map((card) => card.id))));
    state = startRound(state, cards);
    let roundMoves = 0;
    while (!['roundEnd', 'matchEnd'].includes(state.phase)) {
      assert.ok(++roundMoves <= 2000, '2,000-action round bound exceeded');
      const seat =
        state.phase === 'grand'
          ? state.ready.findIndex((r) => !r)
          : state.phase === 'exchange'
            ? state.exchanges.findIndex((e) => !e)
            : state.phase === 'trick'
              ? state.last
              : state.turn;
      assert.ok(Number.isInteger(seat) && seat >= 0 && seat < 6);
      const candidate =
        team(seat) === candidateTeam &&
        (scenario === 'team' || seat === candidateTeam + 2 * (pair % 3));
      const learned = candidate ? choose(state, seat) : null;
      const action = learned || botAction(state, seat);
      if (learned?.type === 'tichu') modelCalls.add(`${state.round}:${seat}`);
      trace.update(JSON.stringify({ round: state.round, seat, action }) + '\n');
      state = act(state, seat, action);
    }
    moves += roundMoves;
    calls.push(
      ...state.callResults.map((call) => {
        assert.equal(call.success, call.seat === state.finish[0]);
        assert.equal(call.delta, call.success ? call.call : -call.call);
        return {
          ...call,
          round: state.round,
          candidateTeam: team(call.seat) === candidateTeam,
          learned: modelCalls.has(`${state.round}:${call.seat}`),
        };
      }),
    );
  }
  assert.ok(Math.max(...state.scores) >= 1000);
  assert.notEqual(state.scores[0], state.scores[1]);
  return {
    candidateTeam,
    rounds: state.round,
    moves,
    scores: state.scores,
    margin: state.scores[candidateTeam] - state.scores[1 - candidateTeam],
    calls,
    decks,
    traceSHA256: trace.digest('hex'),
  };
}

export function playPair(task, choose = learnedSmallAction) {
  const matches = [playMatch(task, 0, choose), playMatch(task, 1, choose)];
  const [a, b] = matches.map((match) => match.decks);
  assert.deepEqual(
    a.slice(0, Math.min(a.length, b.length)),
    b.slice(0, Math.min(a.length, b.length)),
  );
  return { ...task, matches };
}

export function summarize(pairs) {
  return Object.fromEntries(
    ['team', 'mixed'].map((scenario) => {
      const rows = pairs.filter((row) => row.scenario === scenario);
      const matches = rows.flatMap((row) => row.matches);
      const calls = matches.flatMap((match) => match.calls);
      const declarationGroups = {};
      for (const group of ['learned', 'candidateHeuristic', 'incumbent']) {
        const subset = calls.filter((call) =>
          group === 'learned'
            ? call.learned
            : group === 'candidateHeuristic'
              ? call.candidateTeam && !call.learned
              : !call.candidateTeam,
        );
        declarationGroups[group] = {
          count: subset.length,
          successes: subset.filter((call) => call.success).length,
          adjustment: subset.reduce((sum, call) => sum + call.delta, 0),
          large: subset.filter((call) => call.call === 200).length,
        };
      }
      return [
        scenario,
        {
          paired: pairedStatistics(
            rows.map((row) => row.matches.map((match) => match.margin)),
          ),
          rounds: matches.reduce((sum, match) => sum + match.rounds, 0),
          moves: matches.reduce((sum, match) => sum + match.moves, 0),
          declarations: declarationGroups,
        },
      ];
    }),
  );
}

export async function runEvaluation({
  prefix = 'six-t-main-declaration-integration-2026-11-29',
  extraSources = [],
  candidateUrl = null,
} = {}) {
  const args = process.argv.slice(2);
  const smoke = args.includes('--smoke');
  const outArg = args.indexOf('--out');
  assert.ok(outArg >= 0 && args[outArg + 1], '--out required');
  assert.equal(
    args.length,
    smoke ? 3 : 2,
    'Only --out and optional --smoke accepted',
  );
  const out = resolve(args[outArg + 1]);
  mkdirSync(out, { recursive: true });
  const namespace = `${prefix}-${smoke ? 'smoke' : 'final'}-v1`;
  const count = smoke ? 2 : 512;
  const tasks = ['team', 'mixed'].flatMap((scenario) =>
    Array.from({ length: count }, (_, pair) => ({
      namespace: `${namespace}:${scenario}`,
      pair,
      scenario,
    })),
  );
  const sourcePaths = [...SOURCE_FILES, ...extraSources];
  const source = sources(sourcePaths),
    started = Date.now();
  writeFileSync(
    resolve(out, 'manifest.json'),
    JSON.stringify(
      {
        namespace,
        smoke,
        pairsPerScenario: count,
        workers: 8,
        startedAt: new Date(started).toISOString(),
        source,
      },
      null,
      2,
    ) + '\n',
    { flag: 'wx' },
  );
  const journal = openSync(resolve(out, 'pairs.jsonl'), 'wx', 0o600);
  const results = [],
    workers = new Set();
  let next = 0,
    lastProgress = 0;
  const status = (value) =>
    writeFileSync(
      resolve(out, 'status.json'),
      JSON.stringify(
        {
          ...value,
          pid: process.pid,
          completedPairs: results.length,
          totalPairs: tasks.length,
          elapsedSeconds: (Date.now() - started) / 1000,
          updatedAt: new Date().toISOString(),
        },
        null,
        2,
      ) + '\n',
    );
  status({ status: 'running' });
  try {
    await Promise.all(
      Array.from(
        { length: Math.min(8, tasks.length) },
        () =>
          new Promise((resolveWorker, reject) => {
            const worker = new Worker(new URL(import.meta.url), {
              workerData: { source, sourcePaths, candidateUrl },
            });
            workers.add(worker);
            let stopping = false;
            const send = () => {
              if (next < tasks.length) worker.postMessage(tasks[next++]);
              else {
                stopping = true;
                worker.postMessage(null);
              }
            };
            worker.on('message', (result) => {
              results.push(result);
              appendFileSync(journal, JSON.stringify(result) + '\n');
              fsyncSync(journal);
              status({ status: 'running' });
              if (Date.now() - lastProgress > 30000) {
                console.log(
                  JSON.stringify({
                    completedPairs: results.length,
                    totalPairs: tasks.length,
                    elapsedSeconds: Math.round((Date.now() - started) / 1000),
                  }),
                );
                lastProgress = Date.now();
              }
              send();
            });
            worker.on('error', reject);
            worker.on('exit', (code) => {
              workers.delete(worker);
              if (code || !stopping)
                reject(Error(`Unexpected worker exit: ${code}`));
              else resolveWorker();
            });
            send();
          }),
      ),
    );
    assert.deepEqual(
      sources(sourcePaths),
      source,
      'Source changed during evaluation',
    );
    assert.equal(results.length, tasks.length);
    assert.equal(
      new Set(results.map((row) => `${row.scenario}:${row.pair}`)).size,
      tasks.length,
    );
    results.sort(
      (a, b) => a.scenario.localeCompare(b.scenario) || a.pair - b.pair,
    );
    const summary = summarize(results);
    const passed =
      !smoke &&
      summary.team.paired.gameWinRate95[0] > 0.5 &&
      summary.mixed.paired.gameWinRate >= 0.5 &&
      summary.mixed.paired.gameWinRate95[0] >= 0.45;
    writeFileSync(
      resolve(out, 'result.json'),
      JSON.stringify(
        {
          namespace,
          passed,
          engineeringOnly: smoke,
          integrityPassed: true,
          summary,
          source,
          journalSHA256: hash(readFileSync(resolve(out, 'pairs.jsonl'))),
        },
        null,
        2,
      ) + '\n',
      { flag: 'wx' },
    );
    status({ status: 'complete', passed, integrityPassed: true });
    console.log(
      JSON.stringify({
        status: 'complete',
        passed,
        elapsedSeconds: (Date.now() - started) / 1000,
      }),
    );
  } catch (error) {
    await Promise.all([...workers].map((worker) => worker.terminate()));
    status({ status: 'failed', error: String(error) });
    throw error;
  } finally {
    closeSync(journal);
  }
}

if (!isMainThread) {
  assert.deepEqual(sources(workerData.sourcePaths), workerData.source);
  const choose = workerData.candidateUrl
    ? (await import(workerData.candidateUrl)).learnedSmallAction
    : learnedSmallAction;
  assert.equal(typeof choose, 'function', 'Candidate policy export missing');
  parentPort.on('message', (task) => {
    if (task === null) {
      parentPort.close();
      return;
    }
    parentPort.postMessage(playPair(task, choose));
  });
} else if (
  process.argv[1] &&
  resolve(process.argv[1]) === fileURLToPath(import.meta.url)
) {
  await runEvaluation();
}
