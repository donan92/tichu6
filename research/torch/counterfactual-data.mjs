// Fixed synthetic action comparisons. This module never reads production records.
import { createHash } from 'node:crypto';
import {
  openSync,
  closeSync,
  writeSync,
  fsyncSync,
  existsSync,
  linkSync,
  unlinkSync,
} from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { act, botAction, newGame, startRound, team } from '../../src/game.js';
import {
  deal,
  imitationExample,
  observation,
  random,
} from '../day/experiment.mjs';
import { features, optionsFor } from '../dmc/policy.mjs';
import { callScenario, scenarioDeclaration } from './call-scenarios.mjs';

const TERMINAL = new Set(['roundEnd', 'matchEnd']);
const MAX_MOVES = 2000;
const MAX_PAIRS = 16384;
const PAIRINGS = new Set(['uniform', 'teacher-random']);

function checkDeadline(deadline) {
  if (Date.now() / 1000 >= deadline) throw Error('Generation deadline reached');
}

function actingSeat(state) {
  return state.phase === 'grand'
    ? state.ready.findIndex((ready) => !ready)
    : state.phase === 'exchange'
      ? state.exchanges.findIndex((exchange) => !exchange)
      : state.phase === 'trick'
        ? state.last
        : state.turn;
}

function appendHistory(history, state, seat, action) {
  if (action.type === 'exchange') return;
  const entry = { seat, type: action.type };
  if (action.type === 'play')
    entry.cards = action.ids.map((id) => {
      const card = state.hands[seat].find((item) => item.id === id);
      return {
        rank: card.rank,
        suit: card.suit,
        ...(card.special ? { special: card.special } : {}),
      };
    });
  history.push(entry);
  if (history.length > 128) history.shift();
}

/** Match the learned actor's public-information action adapter. */
export function optionAction(state, seat, option) {
  if (option.play.kind === 'pass') return { type: 'pass' };
  return {
    type: 'play',
    ids: option.cards.map((card) => card.id),
    target:
      [(seat + 2) % 6, (seat + 4) % 6]
        .filter((index) => state.hands[index].length)
        .sort((a, b) => state.hands[a].length - state.hands[b].length)[0] ??
      (seat + 2) % 6,
    wish: option.cards.some((card) => card.special === 'mahjong') ? 14 : null,
    phoenixRank: option.play.phoenixRank ?? null,
  };
}

/** Clone a pre-action state and finish using the fixed deterministic bot policy. */
export function rolloutBranch(
  original,
  seat,
  option,
  history = [],
  scenario = null,
  deadline = Infinity,
) {
  if (original.phase !== 'play' || original.turn !== seat)
    throw Error('Counterfactual branch requires the acting play seat');
  checkDeadline(deadline);
  let state = structuredClone(original);
  const publicHistory = structuredClone(history);
  const first = optionAction(state, seat, option);
  appendHistory(publicHistory, state, seat, first);
  state = act(state, seat, first);
  let moves = 1;
  while (!TERMINAL.has(state.phase)) {
    checkDeadline(deadline);
    if (++moves > MAX_MOVES)
      throw Error('Counterfactual rollout exceeded move bound');
    const next = actingSeat(state);
    const action =
      scenarioDeclaration(state, next, scenario) ?? botAction(state, next);
    appendHistory(publicHistory, state, next, action);
    state = act(state, next, action);
  }
  if (!state.delta?.every(Number.isFinite))
    throw Error('Invalid terminal score');
  return {
    value: (state.delta[team(seat)] - state.delta[1 - team(seat)]) / 1000,
    delta: [...state.delta],
    callResults: structuredClone(state.callResults),
    firstOut: state.finish[0],
    moves,
  };
}

export function counterfactualPair({
  state,
  seat,
  optionA,
  optionB,
  history = [],
  scenario = null,
  roundId,
  deadline = Infinity,
}) {
  const visible = observation(state, seat);
  return {
    roundId,
    scenario: scenario?.name ?? 'none',
    seat,
    rowA: features(visible, seat, optionA, history),
    rowB: features(visible, seat, optionB, history),
    returnA: rolloutBranch(state, seat, optionA, history, scenario, deadline)
      .value,
    returnB: rolloutBranch(state, seat, optionB, history, scenario, deadline)
      .value,
  };
}

/** Exactly two draws in either mode; only the compared action pair changes. */
export function pairOptions({
  state,
  seat,
  options,
  history = [],
  pairing = 'uniform',
  drawA,
  drawB,
}) {
  if (!PAIRINGS.has(pairing)) throw Error('Invalid pairing mode');
  if (
    options.length < 2 ||
    ![drawA, drawB].every(
      (draw) => Number.isFinite(draw) && draw >= 0 && draw < 1,
    )
  )
    throw Error('Invalid pair options or draws');
  let a = Math.floor(drawA * options.length);
  if (pairing === 'teacher-random') {
    // The existing adapter canonicalizes Phoenix rank before locating the legal
    // option. Keep target/wish execution in optionAction unchanged for both arms.
    const example = imitationExample(
      state,
      seat,
      botAction(state, seat, { allowDeclarations: false }),
      history,
    );
    if (!example || example.rows.length !== options.length)
      throw Error('Teacher choice is unavailable in sampled decision');
    a = example.index;
  }
  const b = (a + 1 + Math.floor(drawB * (options.length - 1))) % options.length;
  const indices =
    pairing === 'teacher-random' && drawA >= 0.5 ? [b, a] : [a, b];
  return { optionA: options[indices[0]], optionB: options[indices[1]] };
}

/** Sample states before selecting pairs so both arms visit identical decisions. */
export function sampleRound({ namespace, seed, deadline = Infinity }) {
  validateConfig({ namespace, seed, pairs: 1, deadline, pairing: 'uniform' });
  const seat = seed % 2;
  const scenario = callScenario(seed, seat);
  const rng = random(`${namespace}:sampling`, seed);
  let state = startRound(newGame(), deal(`${namespace}:deck`, seed));
  const history = [],
    samples = [];
  let moves = 0,
    seen = 0;
  while (!TERMINAL.has(state.phase)) {
    checkDeadline(deadline);
    if (++moves > MAX_MOVES) throw Error('Source round exceeded move bound');
    const next = actingSeat(state);
    const declaration = scenarioDeclaration(state, next, scenario);
    if (!declaration && state.phase === 'play' && next === seat) {
      const options = optionsFor(observation(state, seat), seat);
      if (options.length > 1) {
        const index = seen < 4 ? seen : Math.floor(rng() * (seen + 1));
        seen++;
        if (index < 4)
          samples[index] = {
            state: structuredClone(state),
            history: structuredClone(history),
            options,
          };
      }
    }
    const action = declaration ?? botAction(state, next);
    appendHistory(history, state, next, action);
    state = act(state, next, action);
  }
  return { seat, scenario, samples, rng };
}

/** Reservoir-sample at most four focal-seat decisions from one complete round. */
export function generateRound({
  namespace,
  seed,
  deadline = Infinity,
  pairing = 'uniform',
  onSample,
}) {
  validateConfig({ namespace, seed, pairs: 1, deadline, pairing });
  const { seat, scenario, samples, rng } = sampleRound({
    namespace,
    seed,
    deadline,
  });
  return samples.map((sample, index) => {
    onSample?.(
      {
        state: sample.state,
        history: sample.history,
        seat,
        scenario,
        roundId: `${namespace}:${seed}`,
      },
      index,
    );
    const chosen = pairOptions({
      ...sample,
      seat,
      pairing,
      drawA: rng(),
      drawB: rng(),
    });
    return counterfactualPair({
      ...sample,
      seat,
      ...chosen,
      scenario,
      roundId: `${namespace}:${seed}`,
      deadline,
    });
  });
}

function validateConfig({
  namespace,
  seed,
  pairs,
  deadline,
  pairing = 'uniform',
}) {
  if (!PAIRINGS.has(pairing)) throw Error('Invalid pairing mode');
  if (
    typeof namespace !== 'string' ||
    namespace.length < 1 ||
    namespace.length > 200 ||
    /[\r\n]/.test(namespace)
  )
    throw Error('Invalid dataset namespace');
  if (!Number.isSafeInteger(seed) || seed < 0 || seed > 2 ** 32 - 1)
    throw Error('Invalid dataset seed');
  if (!Number.isSafeInteger(pairs) || pairs < 1 || pairs > MAX_PAIRS)
    throw Error('Invalid dataset size');
  if (!(deadline === Infinity || (Number.isFinite(deadline) && deadline > 0)))
    throw Error('Invalid deadline');
}

/** Whole source rounds retain one roundId, allowing leakage-free group splits. */
export function generateDataset(config, emit) {
  const {
    namespace,
    seed = 0,
    pairs,
    deadline = Infinity,
    pairing = 'uniform',
  } = config;
  validateConfig({ namespace, seed, pairs, deadline, pairing });
  const counts = {};
  const sourceHash = createHash('sha256');
  let produced = 0,
    rounds = 0;
  while (produced < pairs) {
    if (rounds >= pairs * 8 + 14)
      throw Error('Dataset exhausted source-round bound');
    const remaining = pairs - produced;
    const batch = generateRound({
      namespace,
      seed: seed + rounds++,
      deadline,
      pairing,
      onSample: (sample, index) => {
        if (index < remaining) sourceHash.update(`${JSON.stringify(sample)}\n`);
      },
    });
    for (const row of batch) {
      if (produced === pairs) break;
      emit(row);
      counts[row.scenario] = (counts[row.scenario] ?? 0) + 1;
      produced++;
    }
  }
  return {
    pairs: produced,
    rounds,
    scenarios: counts,
    // Fingerprint of each emitted row's source state/history before action choice.
    // Synthetic hidden cards stay internal; only the digest leaves this module.
    sourceStatesHash: sourceHash.digest('hex'),
  };
}

function main() {
  const { values } = parseArgs({
    options: {
      out: { type: 'string' },
      namespace: { type: 'string' },
      pairs: { type: 'string' },
      seed: { type: 'string', default: '0' },
      deadline: { type: 'string' },
      pairing: { type: 'string', default: 'uniform' },
    },
  });
  if (!values.out) throw Error('--out is required');
  const config = {
    namespace: values.namespace,
    pairs: Number(values.pairs),
    seed: Number(values.seed),
    pairing: values.pairing,
    deadline:
      values.deadline === undefined ? Infinity : Number(values.deadline),
  };
  validateConfig(config);
  checkDeadline(config.deadline);
  // Exclusive creation protects evidence. Hard-link publication cannot replace an
  // existing final file; failed runs retain the partial file for inspection.
  if (existsSync(values.out)) throw Error('Dataset output already exists');
  const partial = `${values.out}.partial`;
  const fd = openSync(partial, 'wx', 0o600);
  try {
    const summary = generateDataset(config, (row) =>
      writeSync(fd, `${JSON.stringify(row)}\n`),
    );
    fsyncSync(fd);
    linkSync(partial, values.out);
    unlinkSync(partial);
    process.stdout.write(`${JSON.stringify(summary)}\n`);
  } finally {
    closeSync(fd);
  }
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
)
  main();
