// Fresh synthetic decisions from a frozen full-223 incumbent. No human records.
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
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
  random,
} from '../day/experiment.mjs';
import {
  callRole,
  callScenario,
  scenarioDeclaration,
} from './call-scenarios.mjs';
import { optionAction } from './counterfactual-data.mjs';
import { appendStructure } from './structure-feature.mjs';
import { appendBomb } from './bomb-feature.mjs';

const MAX_MOVES = 2000;
const terminal = (state) => ['roundEnd', 'matchEnd'].includes(state.phase);
const digest = (value) =>
  createHash('sha256').update(JSON.stringify(value)).digest('hex');
const encode = (rows) =>
  Buffer.from(Float32Array.from(rows.flat()).buffer).toString('base64');

function checkDeadline(deadline) {
  if (Date.now() / 1000 >= deadline) throw Error('Generation deadline reached');
}

function validate({ namespace, seed, deadline, maxSamples = 4 }) {
  if (
    typeof namespace !== 'string' ||
    !namespace.length ||
    namespace.length > 180 ||
    /[\r\n]/.test(namespace) ||
    !Number.isSafeInteger(seed) ||
    seed < 0 ||
    seed > 2 ** 32 - 1 ||
    !(deadline === Infinity || (Number.isFinite(deadline) && deadline > 0)) ||
    !Number.isInteger(maxSamples) ||
    maxSamples < 1 ||
    maxSamples > 4
  )
    throw Error('Invalid incumbent generation configuration');
  checkDeadline(deadline);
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

function advance(state, history, seat, action) {
  const next = act(state, seat, action);
  if (action.type !== 'exchange') {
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
  return next;
}

/** Hidden identities are discarded before either feature head is computed. */
export function incumbentDecision(state, seat, history = []) {
  const visible = observation(state, seat);
  const options = optionsFor(visible, seat);
  if (!options.length || options.length > 4096)
    throw Error('Invalid incumbent option count');
  const rows = appendBomb(
    appendStructure(
      options.map((option) => features(visible, seat, option, history)),
    ),
  );
  return { options, rows };
}

function teacherIndex(state, seat, history, count) {
  const example = imitationExample(
    state,
    seat,
    botAction(state, seat, { allowDeclarations: false }),
    history,
  );
  if (!example && count === 1) return 0;
  if (
    !example ||
    example.rows.length !== count ||
    !Number.isInteger(example.index) ||
    example.index < 0 ||
    example.index >= count
  )
    throw Error('Invalid canonical teacher choice');
  return example.index;
}

/** Physical copies with equal float32 inputs are one possible negative. */
export function canonicalIncumbentRows(rows) {
  const keys = new Map(),
    representatives = [],
    mapping = [];
  for (const [index, row] of rows.entries()) {
    if (
      !Array.isArray(row) ||
      row.length !== 223 ||
      !row.every(
        (value) => Number.isFinite(value) && Math.abs(value) <= 10000,
      ) ||
      row[221] < 0 ||
      row[221] > 1 ||
      ![0, 1].includes(row[222])
    )
      throw Error('Invalid incumbent feature row');
    const key = JSON.stringify(row.slice(0, 221).map(Math.fround));
    if (!keys.has(key)) {
      keys.set(key, representatives.length);
      representatives.push(index);
    } else {
      const previous = rows[representatives[keys.get(key)]];
      if (
        Math.fround(previous[221]) !== Math.fround(row[221]) ||
        previous[222] !== row[222]
      )
        throw Error('Equal base rows have different derived features');
    }
    mapping.push(keys.get(key));
  }
  return { representatives, mapping };
}

async function prediction(predict, rows) {
  const index = await predict(rows);
  if (!Number.isInteger(index) || index < 0 || index >= rows.length)
    throw Error('Invalid incumbent prediction');
  return index;
}

/** Source states always follow the unchanged raw incumbent argmax action. */
export async function sampleIncumbentRound(config, predict) {
  const { namespace, seed, deadline = Infinity, maxSamples = 4 } = config;
  validate({ namespace, seed, deadline, maxSamples });
  const side = seed % 2,
    scenario = callScenario(seed, side);
  const opponent = ['baseline', 'production', 'calls'][seed % 3];
  const reservoir = random(`${namespace}:reservoir`, seed);
  let state = startRound(newGame(), deal(`${namespace}:deck`, seed));
  const history = [],
    samples = [],
    trace = createHash('sha256');
  let moves = 0,
    seen = 0;
  while (!terminal(state)) {
    checkDeadline(deadline);
    if (++moves > MAX_MOVES) throw Error('Source round exceeded move bound');
    const seat = actingSeat(state);
    let action = scenarioDeclaration(state, seat, scenario);
    if (!action && team(seat) === side && state.phase === 'play') {
      const decision = incumbentDecision(state, seat, history);
      const index = await prediction(predict, decision.rows);
      if (canonicalIncumbentRows(decision.rows).representatives.length > 1) {
        const slot =
          seen < maxSamples ? seen : Math.floor(reservoir() * (seen + 1));
        seen++;
        if (slot < maxSamples)
          samples[slot] = {
            state: structuredClone(state),
            history: structuredClone(history),
            seat,
            index,
          };
      }
      action = optionAction(state, seat, decision.options[index]);
    } else if (!action)
      action = (team(seat) === side ? botAction : opponents[opponent])(
        state,
        seat,
      );
    trace.update(JSON.stringify([seat, action]));
    state = advance(state, history, seat, action);
  }
  return {
    samples,
    scenario,
    side,
    opponent,
    moves,
    eligible: seen,
    traceHash: trace.digest('hex'),
  };
}

/** Only the three controlled teammates' continuation policy differs. */
export async function incumbentBranch(
  sample,
  firstIndex,
  context,
  continuation,
  predict,
) {
  if (!['incumbent', 'teacher'].includes(continuation))
    throw Error('Invalid continuation');
  if (sample.state.phase !== 'play' || sample.state.turn !== sample.seat)
    throw Error('Branch requires the acting play seat');
  const { scenario, side, opponent, deadline = Infinity } = context;
  checkDeadline(deadline);
  if (side !== team(sample.seat) || !Object.hasOwn(opponents, opponent))
    throw Error('Invalid controlled team or opponent');
  const originalHash = digest([sample.state, sample.history]);
  let state = structuredClone(sample.state);
  const history = structuredClone(sample.history),
    trace = createHash('sha256');
  const initial = incumbentDecision(state, sample.seat, history);
  if (
    !Number.isInteger(firstIndex) ||
    firstIndex < 0 ||
    firstIndex >= initial.options.length
  )
    throw Error('Invalid first action');
  let action = optionAction(state, sample.seat, initial.options[firstIndex]);
  trace.update(JSON.stringify([sample.seat, action]));
  state = advance(state, history, sample.seat, action);
  let moves = 1;
  while (!terminal(state)) {
    checkDeadline(deadline);
    if (++moves > MAX_MOVES) throw Error('Branch exceeded move bound');
    const seat = actingSeat(state);
    action = scenarioDeclaration(state, seat, scenario);
    if (!action && team(seat) === side && state.phase === 'play') {
      const decision = incumbentDecision(state, seat, history);
      const index =
        continuation === 'incumbent'
          ? await prediction(predict, decision.rows)
          : teacherIndex(state, seat, history, decision.options.length);
      action = optionAction(state, seat, decision.options[index]);
    } else if (!action)
      action = (team(seat) === side ? botAction : opponents[opponent])(
        state,
        seat,
      );
    trace.update(JSON.stringify([seat, action]));
    state = advance(state, history, seat, action);
  }
  if (digest([sample.state, sample.history]) !== originalHash)
    throw Error('Branch mutated source state or history');
  if (!state.delta?.every(Number.isFinite)) throw Error('Nonfinite outcome');
  return {
    value: (state.delta[side] - state.delta[1 - side]) / 1000,
    moves,
    traceHash: trace.digest('hex'),
  };
}

/** Select a uniform feature-distinct negative and an independent A/B flip. */
export function incumbentPairIndices(rows, chosen, draw, flip) {
  if (
    ![draw, flip].every(
      (value) => Number.isFinite(value) && value >= 0 && value < 1,
    )
  )
    throw Error('Invalid pair draws');
  const canonical = canonicalIncumbentRows(rows),
    own = canonical.mapping[chosen];
  if (!Number.isInteger(own) || canonical.representatives.length < 2)
    throw Error('Pair requires distinct canonical choices');
  let alternate = Math.floor(draw * (canonical.representatives.length - 1));
  if (alternate >= own) alternate++;
  const other = canonical.representatives[alternate];
  return {
    chosen,
    other,
    indices: flip < 0.5 ? [chosen, other] : [other, chosen],
  };
}

export async function generateIncumbentRound(config, predict) {
  if (!['pairs', 'anchors'].includes(config.kind))
    throw Error('Invalid dataset kind');
  const context = await sampleIncumbentRound(config, predict);
  const rng = random(`${config.namespace}:pairing`, config.seed);
  const roundId = `${config.namespace}:${config.seed}`,
    groups = [];
  for (const sample of context.samples) {
    checkDeadline(config.deadline ?? Infinity);
    const decision = incumbentDecision(
      sample.state,
      sample.seat,
      sample.history,
    );
    const pair = incumbentPairIndices(
      decision.rows,
      sample.index,
      rng(),
      rng(),
    );
    const common = {
      roundId,
      scenario: context.scenario.name,
      seat: sample.seat,
    };
    const sourceHash = digest([sample.state, sample.history]);
    if (config.kind === 'anchors') {
      groups.push({
        ...common,
        chosen: decision.rows[pair.chosen],
        other: decision.rows[pair.other],
        sourceHash,
        callRole: callRole(sample.state, sample.seat),
      });
      continue;
    }
    const [a, b] = pair.indices;
    const rows = { ...common, rowA: decision.rows[a], rowB: decision.rows[b] };
    const results = {};
    for (const continuation of ['teacher', 'incumbent']) {
      const x = await incumbentBranch(
        sample,
        a,
        { ...context, deadline: config.deadline },
        continuation,
        predict,
      );
      const y = await incumbentBranch(
        sample,
        b,
        { ...context, deadline: config.deadline },
        continuation,
        predict,
      );
      results[continuation] = { ...rows, returnA: x.value, returnB: y.value };
    }
    groups.push({
      ...results,
      sourceHash,
      callRole: callRole(sample.state, sample.seat),
    });
  }
  return {
    type: 'round',
    kind: config.kind,
    roundId,
    scenario: context.scenario.name,
    opponent: context.opponent,
    moves: context.moves,
    eligible: context.eligible,
    traceHash: context.traceHash,
    groups,
  };
}

export async function generateIncumbentDataset(config, predict, emit) {
  const { namespace, seed = 0, deadline, pairs, anchors } = config;
  validate({ namespace, seed, deadline });
  if (
    !Number.isInteger(pairs) ||
    pairs < 1 ||
    pairs > 16384 ||
    !Number.isInteger(anchors) ||
    anchors < 1 ||
    anchors > 32000
  )
    throw Error('Invalid dataset size');
  const counts = {};
  for (const [kind, total, suffix] of [
    ['pairs', pairs, 'outcome'],
    ['anchors', anchors, 'anchor-train'],
  ]) {
    let produced = 0,
      rounds = 0;
    while (produced < total) {
      if (rounds >= total * 8 + 14) throw Error('Source round bound exceeded');
      const result = await generateIncumbentRound(
        {
          namespace: `${namespace}:${suffix}`,
          seed: seed + rounds++,
          deadline,
          maxSamples: Math.min(4, total - produced),
          kind,
        },
        predict,
      );
      produced += result.groups.length;
      await emit(result);
    }
    counts[kind] = { groups: produced, rounds };
  }
  return { type: 'complete', ...counts };
}

async function main() {
  const config = JSON.parse(readFileSync(process.argv[2], 'utf8'));
  const input = readline
    .createInterface({ input: process.stdin })
    [Symbol.asyncIterator]();
  const predict = async (rows) => {
    process.stdout.write(
      `${JSON.stringify({ type: 'predict', rows: encode(rows) })}\n`,
    );
    const { value, done } = await input.next();
    if (done) throw Error('Inference input closed');
    return JSON.parse(value).index;
  };
  const emit = (value) => process.stdout.write(`${JSON.stringify(value)}\n`);
  emit(await generateIncumbentDataset(config, predict, emit));
  process.exit(0);
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
)
  await main();
