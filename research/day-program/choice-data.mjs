import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import {
  act,
  botAction,
  deck,
  newGame,
  startRound,
  team,
} from '../../src/game.js';
import { declarationDeal } from '../bots/verify-declarations.mjs';
import { BASELINE, createChooser } from './policy.js';
import { featureBuilder } from './neural-features.js';
import { simulationAct } from './simulation-act.js';

export function nextSeat(state) {
  return state.phase === 'grand'
    ? state.ready.findIndex((ready) => !ready)
    : state.phase === 'exchange'
      ? state.exchanges.findIndex((exchange) => !exchange)
      : state.phase === 'trick'
        ? state.last
        : state.turn;
}
const terminal = (state) => ['roundEnd', 'matchEnd'].includes(state.phase);
function random(namespace, game) {
  let seed = createHash('sha256')
    .update(`${namespace}:sampling:${game}`)
    .digest()
    .readUInt32LE(0);
  return () => {
    seed += 0x6d2b79f5;
    let t = seed;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** One deterministic round, up to two reservoir choices per tactical stratum. */
export function generateChoices({
  namespace,
  game,
  parameters,
  audit = false,
  fastHistory = false,
  curriculum = null,
  chooserFactory = null,
}) {
  assert.ok(typeof namespace === 'string' && namespace.length <= 200);
  assert.ok(Number.isSafeInteger(game) && game >= 0);
  assert.ok(curriculum === null || curriculum === 'declaration-v1');
  assert.ok(chooserFactory === null || typeof chooserFactory === 'function');
  // Synthetic stress distribution: a single legal caller, not a declaration policy.
  // Cross caller seat/kind with policy mixture and score context independently.
  const declaration = curriculum
    ? { seat: game % 6, kind: Math.floor(game / 6) % 2 ? 'large' : 'small' }
    : null;
  const contextGame = declaration ? Math.floor(game / 12) : game;
  const step = fastHistory ? simulationAct : act;
  const rng = random(namespace, game),
    compact = createChooser(parameters);
  const mixture = contextGame % 4,
    side = Math.floor(contextGame / 4) % 2;
  const chooserFor = (state, seat) =>
    mixture === 0
      ? undefined
      : mixture === 1 ||
          (team(seat) === side &&
            (mixture === 2 ||
              seat === side + 2 * (Math.floor(contextGame / 8) % 3)))
        ? (chooserFactory?.(state, seat) ?? compact)
        : undefined;
  let stressRound = false;
  const policy = (state, seat, chooseOption = chooserFor(state, seat)) => {
    if (stressRound && state.phase === 'grand')
      return {
        type: 'grand',
        call: declaration.kind === 'large' && seat === declaration.seat,
      };
    return botAction(state, seat, {
      ...(chooseOption ? { chooseOption } : {}),
      allowDeclarations: !stressRound,
    });
  };
  let state = newGame(),
    prefixMoves = 0;
  const targetRound = 1 + (Math.floor(contextGame / 16) % 8);
  for (let round = 1; round <= targetRound; round++) {
    state = startRound(state, declarationDeal(deck(), namespace, game, round));
    if (round === targetRound) break;
    const beginning = structuredClone(state);
    let steps = 0;
    while (!terminal(state)) {
      assert.ok(++steps <= 2000);
      const seat = nextSeat(state);
      state = step(state, seat, policy(state, seat));
    }
    prefixMoves += steps;
    if (state.phase === 'matchEnd') {
      state = beginning;
      break;
    }
  }
  let moves = 0;
  stressRound = Boolean(declaration);
  let callEvidence;
  const reservoirs = new Map(),
    counts = {},
    samples = [];
  while (!terminal(state)) {
    assert.ok(++moves <= 2000);
    // A Small declaration before the first exchange lets teammates react to it.
    // The engine, rather than a state.calls mutation, validates and records it.
    if (
      declaration?.kind === 'small' &&
      state.phase === 'exchange' &&
      !state.calls[declaration.seat]
    ) {
      callEvidence = {
        phase: state.phase,
        visibleIds: state.hands[declaration.seat].map((card) => card.id),
        played: state.played[declaration.seat],
      };
      state = step(state, declaration.seat, { type: 'tichu' });
      continue;
    }
    const seat = nextSeat(state);
    const base = chooserFor(state, seat) ?? createChooser(BASELINE);
    let captured;
    const action = policy(state, seat, (hand, shapes, options, context) => {
      const chosen = base(hand, shapes, options, context);
      if (options.length > 1)
        captured = {
          shapes,
          options,
          chosen,
          // Always observe the deployment chooser's compact fallback when using
          // neural continuations; remaining alternatives stay uniformly sampled.
          anchor: chooserFactory
            ? compact(hand, shapes, options, context)
            : chosen,
        };
      return chosen;
    });
    if (declaration?.kind === 'large' && action.type === 'grand' && action.call)
      callEvidence = {
        phase: state.phase,
        // Only the initial ten are visible when a Large call is made.
        visibleIds: [...state.first[seat]],
        played: state.played[seat],
      };
    if (captured) {
      const category = declaration
        ? `${declaration.kind}-${
            seat === declaration.seat
              ? 'own'
              : team(seat) === team(declaration.seat)
                ? 'teammate'
                : 'opponent'
          }`
        : state.calls.some(Boolean)
          ? 'caller'
          : captured.options.some((option) => option.play.bomb)
            ? 'bomb'
            : state.top
              ? 'response'
              : 'lead';
      counts[category] = (counts[category] || 0) + 1;
      const items = reservoirs.get(category) ?? [];
      const index =
        items.length < 2 ? items.length : Math.floor(rng() * counts[category]);
      if (index < 2)
        items[index] = {
          state,
          seat,
          move: moves,
          action,
          ...captured,
          category,
        };
      reservoirs.set(category, items);
    }
    state = step(state, seat, action);
  }
  let branches = 0,
    branchMoves = 0;
  for (const sample of [...reservoirs.values()]
    .flat()
    .toSorted((a, b) => a.move - b.move)) {
    const anchors =
      sample.anchor === sample.chosen
        ? [sample.chosen]
        : [sample.chosen, sample.anchor];
    const others = sample.options.filter((option) => !anchors.includes(option));
    // Uniform sampling without replacement; no outcome-based alternative selection.
    for (let i = others.length - 1; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      [others[i], others[j]] = [others[j], others[i]];
    }
    const options = [...anchors, ...others.slice(0, 4 - anchors.length)],
      encode = featureBuilder(sample.state, sample.seat, sample.shapes);
    const actions = options.map((option) =>
      policy(sample.state, sample.seat, () => option),
    );
    assert.deepEqual(actions[0], sample.action);
    const outcomes = actions.map((action) => {
      let branch = step(sample.state, sample.seat, action),
        steps = 1;
      while (!terminal(branch)) {
        assert.ok(++steps <= 2000);
        const seat = nextSeat(branch);
        branch = step(branch, seat, policy(branch, seat));
      }
      branches++;
      branchMoves += steps;
      return {
        margin:
          branch.delta[team(sample.seat)] - branch.delta[1 - team(sample.seat)],
        moves: steps,
        delta: branch.delta,
      };
    });
    assert.equal(
      outcomes[0].margin,
      state.delta[team(sample.seat)] - state.delta[1 - team(sample.seat)],
    );
    samples.push({
      game,
      round: sample.state.round,
      move: sample.move,
      seat: sample.seat,
      mixture,
      category: sample.category,
      rows: options.map(encode),
      outcomes,
      ...(audit
        ? { state: sample.state, actions }
        : { actions: actions.map((action) => action.ids) }),
    });
  }
  const dealSHA256 = createHash('sha256')
    .update(
      declarationDeal(deck(), namespace, game, 1)
        .map((card) => card.id)
        .join(','),
    )
    .digest('hex');
  return {
    game,
    dealSHA256,
    ...(declaration
      ? { declaration: { ...declaration, ...callEvidence } }
      : {}),
    samples,
    moves,
    prefixMoves,
    branches,
    branchMoves,
    counts,
  };
}
