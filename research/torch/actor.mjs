// Synthetic trajectories only. No production server or human records are read.
import net from 'node:net';
import {
  callScenario,
  scenarioDeclaration,
  callRole,
} from './call-scenarios.mjs';
import readline from 'node:readline';
import { act, botAction, newGame, startRound, team } from '../../src/game.js';
import { optionsFor, features } from '../dmc/policy.mjs';
import { strategyMetrics, recordStrategy } from './strategy-metrics.mjs';
import {
  deal,
  random,
  observation,
  opponents,
  imitationExample,
} from '../day/experiment.mjs';
const socket = net.createConnection(process.argv[2]);
const actor = Number(process.argv[3]);
const waiting = [];
readline.createInterface({ input: socket }).on('line', (line) => {
  const pending = waiting.shift();
  if (!pending) throw Error('Unexpected learner reply');
  const message = JSON.parse(line);
  if (message.error) pending.reject(Error(message.error));
  else pending.resolve(message);
});
socket.on('error', (error) => {
  for (const p of waiting.splice(0)) p.reject(error);
});
socket.on('close', () => {
  for (const p of waiting.splice(0)) p.reject(Error('Learner disconnected'));
});
const rpc = (message) =>
  new Promise((resolve, reject) => {
    waiting.push({ resolve, reject });
    socket.write(JSON.stringify(message) + '\n');
  });
const encode = (rows) =>
  Buffer.from(Float32Array.from(rows.flat()).buffer).toString('base64');
async function play(task) {
  const roundStarted = performance.now();
  const timings = {
    featuresMs: 0,
    inferenceWaitMs: 0,
    engineMs: 0,
    predictionCalls: 0,
  };
  const agreement = { same: 0, total: 0 };
  const behavior = strategyMetrics();
  const scenario = task.callScenarios
    ? callScenario(task.seed, task.modelTeam)
    : null;
  const callCoverage = { self: 0, partner: 0, opponent: 0, none: 0 };
  let s = startRound(newGame(), deal(task.namespace + ':deck', task.seed));
  const rng = random(task.namespace + ':policy', task.seed),
    history = [],
    samples = [],
    demonstrations = [];
  let seen = 0,
    demoSeen = 0,
    moves = 0;
  const retain = (a, sample, n) => {
    if (!sample) return n;
    n++;
    if (a.length < 32) a.push(sample);
    else {
      const i = Math.floor(rng() * n);
      if (i < 32) a[i] = sample;
    }
    return n;
  };
  while (!['roundEnd', 'matchEnd'].includes(s.phase)) {
    if (++moves > 2000) throw Error('Round exceeded move bound');
    const seat =
      s.phase === 'grand'
        ? s.ready.findIndex((v) => !v)
        : s.phase === 'exchange'
          ? s.exchanges.findIndex((v) => !v)
          : s.phase === 'trick'
            ? s.last
            : s.turn;
    const learned =
      task.kind !== 'warm' &&
      (task.modelTeam === null ||
        (team(seat) === task.modelTeam &&
          Math.floor(seat / 2) < task.modelSeats));
    let action = scenarioDeclaration(s, seat, scenario);
    if (!action && learned && s.phase === 'play') {
      callCoverage[callRole(s, seat)]++;
      const featureStarted = performance.now();
      const v = observation(s, seat),
        options = optionsFor(v, seat),
        rows = options.map((o) => features(v, seat, o, history));
      if (!options.length) throw Error('No legal model actions');
      timings.featuresMs += performance.now() - featureStarted;
      const inferenceStarted = performance.now();
      const reply = await rpc({
        type: 'predict',
        model: task.model,
        rows: encode(rows),
      });
      timings.inferenceWaitMs += performance.now() - inferenceStarted;
      timings.predictionCalls++;
      if (
        !Number.isSafeInteger(reply.index) ||
        reply.index < 0 ||
        reply.index >= options.length
      )
        throw Error('Invalid model action index');
      let index = reply.index;
      if (task.kind === 'evaluation') {
        const d = imitationExample(
          s,
          seat,
          botAction(s, seat, { allowDeclarations: false }),
          history,
        );
        if (d && d.rows.length === options.length) {
          agreement.total++;
          if (d.index === index) agreement.same++;
        }
      }
      if (task.kind === 'train' && rng() < 0.1)
        index = Math.floor(rng() * options.length);
      const o = options[index];
      if (task.behaviorMetrics && task.kind === 'evaluation')
        recordStrategy(behavior, v, seat, options, index);
      action =
        o.play.kind === 'pass'
          ? { type: 'pass' }
          : {
              type: 'play',
              ids: o.cards.map((c) => c.id),
              target:
                [(seat + 2) % 6, (seat + 4) % 6]
                  .filter((i) => s.hands[i].length)
                  .sort((a, b) => s.hands[a].length - s.hands[b].length)[0] ??
                (seat + 2) % 6,
              wish: o.cards.some((c) => c.special === 'mahjong') ? 14 : null,
              phoenixRank: o.play.phoenixRank ?? null,
            };
      if (task.kind === 'train' && options.length > 1)
        seen = retain(samples, { row: rows[index], team: team(seat) }, seen);
    } else if (!action)
      action = (
        learned || task.kind === 'warm' ? botAction : opponents[task.opponent]
      )(s, seat);
    if (task.kind === 'warm')
      demoSeen = retain(
        demonstrations,
        imitationExample(s, seat, action, history),
        demoSeen,
      );
    const before = s;
    const engineStarted = performance.now();
    s = act(s, seat, action);
    timings.engineMs += performance.now() - engineStarted;
    if (action.type !== 'exchange') {
      const entry = { seat, type: action.type };
      if (action.type === 'play')
        entry.cards = action.ids.map((id) => {
          const c = before.hands[seat].find((c) => c.id === id);
          return {
            rank: c.rank,
            suit: c.suit,
            ...(c.special ? { special: c.special } : {}),
          };
        });
      history.push(entry);
      if (history.length > 128) history.shift();
    }
  }
  if (!s.delta?.every(Number.isFinite)) throw Error('Invalid round reward');
  const rows = [],
    targets = [];
  if (task.kind === 'warm')
    for (const d of demonstrations) {
      const alternative =
        (d.index + 1 + Math.floor(rng() * (d.rows.length - 1))) % d.rows.length;
      rows.push(d.rows[d.index], d.rows[alternative]);
      targets.push(0.1, -0.1);
    }
  if (task.kind === 'train')
    for (const d of samples) {
      rows.push(d.row);
      targets.push((s.delta[d.team] - s.delta[1 - d.team]) / 1000);
    }
  return {
    type: 'result',
    task: task.id,
    delta: s.delta,
    moves,
    rows: rows.length ? encode(rows) : null,
    targets,
    agreement,
    ...(task.behaviorMetrics
      ? { behavior, firstOut: team(s.finish[0]) === task.modelTeam }
      : {}),
    callCoverage,
    callScenario: scenario?.name ?? 'none',
    callOutcomes: s.callResults.map(({ seat, call, success }) => ({
      seat,
      points: call,
      success,
    })),
    timings: { ...timings, roundMs: performance.now() - roundStarted },
  };
}
try {
  for (;;) {
    const task = await rpc({ type: 'task', actor });
    if (task.stop) break;
    if (task.wait) {
      await new Promise((r) => setTimeout(r, 100));
      continue;
    }
    await rpc(await play(task));
  }
  socket.end();
} catch (error) {
  console.error(String(error));
  socket.destroy();
  process.exitCode = 1;
}
