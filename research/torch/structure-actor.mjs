// Evaluation-only actor for the isolated scalar structure-feature experiment.
import net from 'node:net';
import readline from 'node:readline';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { act, botAction, newGame, startRound, team } from '../../src/game.js';
import { features, optionsFor } from '../dmc/policy.mjs';
import {
  deal,
  imitationExample,
  observation,
  opponents,
} from '../day/experiment.mjs';
import {
  callRole,
  callScenario,
  scenarioDeclaration,
} from './call-scenarios.mjs';
import { optionAction } from './counterfactual-data.mjs';
import { strategyMetrics, recordStrategy } from './strategy-metrics.mjs';
import { appendStructure } from './structure-feature.mjs';

const encode = (rows) =>
  Buffer.from(Float32Array.from(rows.flat()).buffer).toString('base64');

export async function playStructureRound(
  task,
  predict,
  augment = appendStructure,
) {
  if (
    typeof augment !== 'function' ||
    task.kind !== 'evaluation' ||
    ![0, 1].includes(task.modelTeam) ||
    !Number.isInteger(task.modelSeats) ||
    task.modelSeats < 1 ||
    task.modelSeats > 3 ||
    !Object.hasOwn(opponents, task.opponent) ||
    (task.teacherReference !== undefined &&
      typeof task.teacherReference !== 'boolean')
  )
    throw Error('Structure actor requires a valid evaluation task');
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
  let state = startRound(newGame(), deal(task.namespace + ':deck', task.seed));
  const history = [];
  let moves = 0;
  while (!['roundEnd', 'matchEnd'].includes(state.phase)) {
    if (++moves > 2000) throw Error('Round exceeded move bound');
    const seat =
      state.phase === 'grand'
        ? state.ready.findIndex((v) => !v)
        : state.phase === 'exchange'
          ? state.exchanges.findIndex((v) => !v)
          : state.phase === 'trick'
            ? state.last
            : state.turn;
    const controlled =
      team(seat) === task.modelTeam && Math.floor(seat / 2) < task.modelSeats;
    let action = scenarioDeclaration(state, seat, scenario);
    if (!action && controlled && state.phase === 'play') {
      callCoverage[callRole(state, seat)]++;
      const featureStarted = performance.now();
      const visible = observation(state, seat);
      const options = optionsFor(visible, seat);
      if (!options.length) throw Error('No legal model actions');
      const rows = augment(
        options.map((option) => features(visible, seat, option, history)),
      );
      const example = imitationExample(
        state,
        seat,
        botAction(state, seat, { allowDeclarations: false }),
        history,
      );
      timings.featuresMs += performance.now() - featureStarted;
      let index;
      if (task.teacherReference) {
        if (!example && options.length !== 1)
          throw Error('Teacher reference is missing a multi-option label');
        index = example?.index ?? 0;
      } else {
        const inferenceStarted = performance.now();
        const reply = await predict({
          type: 'predict',
          model: task.model,
          rows: encode(rows),
        });
        timings.inferenceWaitMs += performance.now() - inferenceStarted;
        timings.predictionCalls++;
        index = reply.index;
      }
      if (!Number.isSafeInteger(index) || index < 0 || index >= options.length)
        throw Error('Invalid structure-model action index');
      if (example && example.rows.length === options.length) {
        agreement.total++;
        if (example.index === index) agreement.same++;
      }
      if (task.behaviorMetrics)
        recordStrategy(behavior, visible, seat, options, index);
      action = optionAction(state, seat, options[index]);
    } else if (!action)
      action = (controlled ? botAction : opponents[task.opponent])(state, seat);
    const before = state;
    const engineStarted = performance.now();
    state = act(state, seat, action);
    timings.engineMs += performance.now() - engineStarted;
    if (action.type !== 'exchange') {
      const entry = { seat, type: action.type };
      if (action.type === 'play')
        entry.cards = action.ids.map((id) => {
          const card = before.hands[seat].find((item) => item.id === id);
          return {
            rank: card.rank,
            suit: card.suit,
            ...(card.special ? { special: card.special } : {}),
          };
        });
      history.push(entry);
      if (history.length > 128) history.shift();
    }
  }
  if (!state.delta?.every(Number.isFinite)) throw Error('Invalid round reward');
  return {
    type: 'result',
    task: task.id,
    delta: state.delta,
    moves,
    rows: null,
    targets: [],
    agreement,
    ...(task.behaviorMetrics
      ? { behavior, firstOut: team(state.finish[0]) === task.modelTeam }
      : {}),
    callCoverage,
    callScenario: scenario?.name ?? 'none',
    callOutcomes: state.callResults.map(({ seat, call, success }) => ({
      seat,
      points: call,
      success,
    })),
    timings: { ...timings, roundMs: performance.now() - roundStarted },
  };
}

export async function runStructureActor(playRound = playStructureRound) {
  const socket = net.createConnection(process.argv[2]);
  const actor = Number(process.argv[3]);
  const waiting = [];
  readline.createInterface({ input: socket }).on('line', (line) => {
    const pending = waiting.shift();
    if (!pending) throw Error('Unexpected structure learner reply');
    const message = JSON.parse(line);
    if (message.error) pending.reject(Error(message.error));
    else pending.resolve(message);
  });
  socket.on('error', (error) => {
    for (const pending of waiting.splice(0)) pending.reject(error);
  });
  socket.on('close', () => {
    for (const pending of waiting.splice(0))
      pending.reject(Error('Learner disconnected'));
  });
  const rpc = (message) =>
    new Promise((resolve, reject) => {
      waiting.push({ resolve, reject });
      socket.write(JSON.stringify(message) + '\n');
    });
  try {
    for (;;) {
      const task = await rpc({ type: 'task', actor });
      if (task.stop) break;
      if (task.wait) {
        await new Promise((r) => setTimeout(r, 100));
        continue;
      }
      await rpc(await playRound(task, rpc));
    }
    socket.end();
  } catch (error) {
    console.error(String(error));
    socket.destroy();
    process.exitCode = 1;
  }
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
)
  await runStructureActor();
