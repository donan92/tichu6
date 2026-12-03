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
import { neuralPolicy } from '../day-program/neural-policy.js';
import { simulationAct } from '../day-program/simulation-act.js';
import { nextSeat } from '../day-program/choice-data.mjs';
import { passChoice } from './pass-policy.mjs';

const hash = (text) => createHash('sha256').update(text).digest('hex');
const terminal = (s) => ['roundEnd', 'matchEnd'].includes(s.phase);

/** Fixed card-base continuation; labels include both good and harmful passes. */
export function generatePassChoices({
  namespace,
  game,
  parameters,
  cardBase,
  policyBase = null,
  threshold,
  audit = false,
  fastHistory = false,
}) {
  const base = policyBase ?? neuralPolicy(cardBase, parameters, threshold);
  const declaration = [null, 'small', 'large'][Math.floor(game / 6) % 3];
  const caller = game % 6;
  const mixture = Math.floor(game / 18) % 3;
  const step = fastHistory ? simulationAct : act;
  const isNeural = (seat) =>
    mixture === 0 ||
    (mixture === 1 ? team(seat) === team(caller) : seat === caller);
  let stressRound = false;
  const policy = (s, seat) => {
    if (stressRound && s.phase === 'grand')
      return {
        type: 'grand',
        call: declaration === 'large' && seat === caller,
      };
    return (!isNeural(seat) ? botAction : base)(s, seat, {
      allowDeclarations: !stressRound,
    });
  };
  let state = newGame(),
    prefixMoves = 0;
  const targetRound = 1 + (Math.floor(game / 54) % 4);
  for (let round = 1; round <= targetRound; round++) {
    state = startRound(state, declarationDeal(deck(), namespace, game, round));
    if (round === targetRound) break;
    const beginning = state;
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
  stressRound = Boolean(declaration);
  let moves = 0,
    branchMoves = 0;
  const selected = new Map();
  while (!terminal(state)) {
    assert.ok(++moves <= 2000);
    if (
      declaration === 'small' &&
      state.phase === 'exchange' &&
      !state.calls[caller]
    ) {
      state = step(state, caller, { type: 'tichu' });
      continue;
    }
    const seat = nextSeat(state),
      action = policy(state, seat);
    // Learn decisions the frozen card model would make, not incumbent-only turns.
    const eligible = isNeural(seat);
    const choice = eligible ? passChoice(state, seat, action) : null;
    if (choice) {
      const role = !declaration
        ? 'natural'
        : seat === caller
          ? 'own'
          : team(seat) === team(caller)
            ? 'teammate'
            : 'opponent';
      const category = declaration ? declaration + '-' + role : role;
      const priority = hash(namespace + ':' + game + ':' + moves);
      const slot = category + ':' + team(seat);
      if (!selected.has(slot) || priority < selected.get(slot).priority)
        selected.set(slot, {
          state,
          seat,
          move: moves,
          category,
          priority,
          choice,
        });
    }
    state = step(state, seat, action);
  }
  const samples = [];
  for (const sample of [...selected.values()].sort((a, b) => a.move - b.move)) {
    const outcomes = sample.choice.actions.map((action) => {
      let branch = step(sample.state, sample.seat, action),
        steps = 1;
      while (!terminal(branch)) {
        assert.ok(++steps <= 2000);
        const seat = nextSeat(branch);
        branch = step(branch, seat, policy(branch, seat));
      }
      branchMoves += steps;
      const side = team(sample.seat);
      return {
        margin: branch.delta[side] - branch.delta[1 - side],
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
      seat: sample.seat,
      move: sample.move,
      category: sample.category,
      rows: sample.choice.rows,
      outcomes,
      ...(audit ? { state: sample.state, actions: sample.choice.actions } : {}),
    });
  }
  return {
    game,
    dealSHA256: hash(
      declarationDeal(deck(), namespace, game, 1)
        .map((c) => c.id)
        .join(','),
    ),
    samples,
    moves,
    prefixMoves,
    branches: samples.length * 2,
    branchMoves,
    counts: {},
    passContext: { declaration, caller, mixture },
  };
}
