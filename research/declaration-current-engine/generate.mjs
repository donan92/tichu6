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
import { declarationDeal } from '../bots/verify-declarations.mjs';
import { declarationFeatures } from '../declaration-integration/model.js';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const hash = (value) => createHash('sha256').update(value).digest('hex');
const SOURCES = [
  'src/game.js',
  'src/messages.js',
  'src/bot-structure.js',
  'src/bot-declaration.js',
  'research/bots/verify-declarations.mjs',
  'research/declaration-integration/model.js',
  'research/declaration-current-engine/generate.mjs',
  'research/declaration-current-engine/PLAN.md',
];
const sources = () =>
  Object.fromEntries(
    SOURCES.map((path) => [path, hash(readFileSync(resolve(ROOT, path)))]),
  );

function finish(state, seat, call) {
  const trace = createHash('sha256');
  let moves = 0;
  if (call) state = act(state, seat, { type: 'tichu' });
  while (state.phase !== 'roundEnd') {
    assert.ok(++moves <= 2000, 'Action bound exceeded');
    const actor =
      state.phase === 'exchange'
        ? state.exchanges.findIndex((e) => !e)
        : state.phase === 'trick'
          ? state.last
          : state.turn;
    const action = botAction(state, actor);
    trace.update(JSON.stringify({ actor, action }) + '\n');
    state = act(state, actor, action);
  }
  return {
    margin: state.delta[team(seat)] - state.delta[1 - team(seat)],
    scores: state.delta,
    moves,
    traceSHA256: trace.digest('hex'),
    focalCall: state.calls[seat],
    focalFirst: state.finish[0] === seat,
  };
}

export function generateContext({ namespace, split, index, worlds }) {
  const seat = index % 6;
  let observation, own;
  // A focal player who already called Large is outside the model's contract.
  for (let attempt = 0; attempt < 256; attempt++) {
    const cards = declarationDeal(
      deck(),
      `${namespace}:${split}:own:${attempt}`,
      index,
      0,
    );
    own = cards.slice(0, 18);
    const sample = startRound(newGame(), cards);
    if (!botAction(sample, 0).call) {
      observation = {
        ownIds: own.map((c) => c.id).sort(),
        firstTenIds: own
          .slice(0, 10)
          .map((c) => c.id)
          .sort(),
        focalSeat: seat,
      };
      break;
    }
  }
  assert.ok(observation, 'No eligible own hand');
  const ids = new Set(observation.ownIds),
    remaining = deck().filter((c) => !ids.has(c.id));
  const outcomes = [];
  for (let attempt = 0; outcomes.length < worlds && attempt < 256; attempt++) {
    const hidden = declarationDeal(
      remaining,
      `${namespace}:${split}:hidden`,
      index,
      attempt,
    );
    const cards = [];
    let cursor = 0;
    for (let i = 0; i < 6; i++)
      cards.push(...(i === seat ? own : hidden.slice(cursor, (cursor += 18))));
    let state = startRound(newGame(), cards);
    for (let actor = 0; actor < 6; actor++)
      state = act(state, actor, botAction(state, actor));
    if (state.calls.some(Boolean)) continue;
    for (let actor = 0; actor < seat; actor++)
      state = act(state, actor, botAction(state, actor));
    assert.equal(state.phase, 'exchange');
    assert.equal(state.exchanges[seat], null);
    const call = finish(structuredClone(state), seat, true);
    const baseline = finish(structuredClone(state), seat, false);
    outcomes.push({
      attempt,
      deckSHA256: hash(JSON.stringify(cards.map((c) => c.id))),
      call,
      baseline,
      gain: call.margin - baseline.margin,
    });
  }
  assert.equal(outcomes.length, worlds, 'Eligible world bound exceeded');
  const features = declarationFeatures(observation);
  return {
    split,
    index,
    observation,
    features,
    worlds: outcomes,
    group: hash(JSON.stringify(features.slice(0, 56))),
    target: outcomes.reduce((sum, world) => sum + world.gain, 0) / worlds,
  };
}

async function run() {
  const args = process.argv.slice(2),
    smoke = args.includes('--smoke');
  const at = args.indexOf('--out');
  assert.ok(at >= 0 && args[at + 1]);
  assert.equal(args.length, smoke ? 3 : 2);
  const out = resolve(args[at + 1]);
  mkdirSync(out, { recursive: true });
  const namespace = `six-t-current-engine-declaration-2026-11-29-${smoke ? 'smoke' : 'development'}-v1`;
  const tasks = ['train', 'validation'].flatMap((split) =>
    Array.from(
      { length: smoke ? 6 : split === 'train' ? 4096 : 768 },
      (_, index) => ({
        namespace,
        split,
        index,
        worlds: smoke ? 2 : split === 'train' ? 8 : 16,
      }),
    ),
  );
  const source = sources(),
    start = Date.now();
  writeFileSync(
    resolve(out, 'manifest.json'),
    JSON.stringify(
      {
        namespace,
        source,
        smoke,
        tasks: tasks.length,
        startedAt: new Date().toISOString(),
      },
      null,
      2,
    ) + '\n',
    { flag: 'wx' },
  );
  const handles = Object.fromEntries(
    ['train', 'validation'].map((split) => [
      split,
      openSync(resolve(out, `${split}.jsonl`), 'wx', 0o600),
    ]),
  );
  let next = 0,
    completed = 0,
    branches = 0,
    moves = 0,
    lastProgress = 0;
  const groups = new Set(),
    workers = new Set();
  const status = (state, error) =>
    writeFileSync(
      resolve(out, 'status.json'),
      JSON.stringify(
        {
          status: state,
          error,
          completed,
          total: tasks.length,
          branches,
          moves,
          pid: process.pid,
          elapsedSeconds: (Date.now() - start) / 1000,
          updatedAt: new Date().toISOString(),
        },
        null,
        2,
      ) + '\n',
    );
  status('running');
  try {
    await Promise.all(
      Array.from(
        { length: 12 },
        () =>
          new Promise((done, reject) => {
            const worker = new Worker(new URL(import.meta.url), {
              workerData: { source },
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
            worker.on('message', (row) => {
              try {
                assert.ok(
                  !groups.has(row.group),
                  'Duplicate own-hand face counts',
                );
                groups.add(row.group);
                appendFileSync(handles[row.split], JSON.stringify(row) + '\n');
                fsyncSync(handles[row.split]);
                completed++;
                branches += row.worlds.length * 2;
                moves += row.worlds.reduce(
                  (sum, world) => sum + world.call.moves + world.baseline.moves,
                  0,
                );
                status('running');
                if (Date.now() - lastProgress > 30000) {
                  console.log(
                    JSON.stringify({
                      completed,
                      total: tasks.length,
                      branches,
                      elapsedSeconds: Math.round((Date.now() - start) / 1000),
                    }),
                  );
                  lastProgress = Date.now();
                }
                send();
              } catch (error) {
                reject(error);
              }
            });
            worker.on('error', reject);
            worker.on('exit', (code) => {
              workers.delete(worker);
              if (code || !stopping) reject(Error(`Worker exit ${code}`));
              else done();
            });
            send();
          }),
      ),
    );
    assert.deepEqual(sources(), source);
    assert.equal(completed, tasks.length);
    const files = Object.fromEntries(
      ['train', 'validation'].map((split) => [
        `${split}.jsonl`,
        hash(readFileSync(resolve(out, `${split}.jsonl`))),
      ]),
    );
    writeFileSync(
      resolve(out, 'seal.json'),
      JSON.stringify(
        { source, files, completed, branches, moves, smoke },
        null,
        2,
      ) + '\n',
      { flag: 'wx' },
    );
    status('complete');
    console.log(
      JSON.stringify({
        status: 'complete',
        completed,
        branches,
        elapsedSeconds: (Date.now() - start) / 1000,
      }),
    );
  } catch (error) {
    await Promise.all([...workers].map((worker) => worker.terminate()));
    status('failed', String(error));
    throw error;
  } finally {
    Object.values(handles).forEach(closeSync);
  }
}

if (!isMainThread) {
  assert.deepEqual(sources(), workerData.source);
  parentPort.on('message', (task) => {
    if (task === null) {
      parentPort.close();
      return;
    }
    parentPort.postMessage(generateContext(task));
  });
} else if (
  process.argv[1] &&
  resolve(process.argv[1]) === fileURLToPath(import.meta.url)
)
  await run();
