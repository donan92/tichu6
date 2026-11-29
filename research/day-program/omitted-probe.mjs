import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import {
  act,
  botAction,
  team,
  deck,
  newGame,
  startRound,
} from '../../src/game.js';
import { declarationDeal } from '../bots/verify-declarations.mjs';
import { simulatePair } from './simulation.mjs';
import { simulationAct } from './simulation-act.js';
import { nextSeat } from './choice-data.mjs';
import { featureBuilder } from './neural-features.js';
import {
  actionForOption,
  omittedChoices,
  optionKey,
} from './omitted-actions.mjs';

const terminal = (state) => ['roundEnd', 'matchEnd'].includes(state.phase);
function random(namespace, pair) {
  let value =
    createHash('sha256')
      .update(`${namespace}:reservoir:${pair}`)
      .digest()
      .readUInt32LE(0) || 1;
  return () => {
    value ^= value << 13;
    value ^= value >>> 17;
    value ^= value << 5;
    return (value >>> 0) / 4294967296;
  };
}

/** Full hidden states produce labels only; proposals use the public feature encoder. */
export function probeOmittedPair({
  namespace,
  pair,
  policy,
  predict,
  declaration = null,
  fastHistory = true,
  audit = false,
  warmupRounds = 0,
}) {
  assert.ok(
    Number.isInteger(warmupRounds) && warmupRounds >= 0 && warmupRounds <= 7,
  );
  const step = fastHistory ? simulationAct : act;
  const rng = random(namespace, pair),
    counts = new Map(),
    reservoirs = new Map();
  let decisions = 0,
    prefixMoves = 0;
  const startStateForTeam = warmupRounds
    ? (candidateTeam) => {
        let state = newGame();
        for (let round = 0; round < warmupRounds; round++) {
          const previous = structuredClone(state);
          state = startRound(
            state,
            declarationDeal(deck(), namespace, pair, state.round + 1),
          );
          let moves = 0;
          while (!terminal(state)) {
            assert.ok(++moves <= 2000);
            const seat = nextSeat(state);
            state = step(
              state,
              seat,
              team(seat) === candidateTeam
                ? policy(state, seat)
                : botAction(state, seat),
            );
          }
          prefixMoves += moves;
          // Sample the actual last-round context if this match ends early; never
          // manufacture a post-match state or arbitrary synthetic score totals.
          if (state.phase === 'matchEnd') return previous;
        }
        return state;
      }
    : undefined;
  const original = simulatePair({
    namespace,
    pair,
    declaration,
    fastHistory,
    startStateForTeam,
    actionForCandidate(state, seat, options) {
      const action = policy(state, seat, options),
        boundary = omittedChoices(state, seat, action, options);
      decisions++;
      for (const group of boundary?.groups ?? []) {
        const key = `${team(seat)}:${group.category}`,
          count = (counts.get(key) ?? 0) + 1;
        counts.set(key, count);
        if (rng() < 1 / count)
          reservoirs.set(key, {
            state,
            seat,
            action,
            base: boundary.base,
            shapes: boundary.shapes,
            ...group,
            decision: decisions,
          });
      }
      return action;
    },
  });
  let branchMoves = 0;
  const samples = [...reservoirs.values()]
    .sort((a, b) => a.decision - b.decision)
    .map((sample) => {
      const encode = featureBuilder(sample.state, sample.seat, sample.shapes);
      const ranked = sample.alternatives.map((option) => ({
        option,
        value: predict(encode(option)),
      }));
      assert.ok(ranked.every(({ value }) => Number.isFinite(value)));
      ranked.sort(
        (a, b) =>
          b.value - a.value ||
          optionKey(a.option).localeCompare(optionKey(b.option)),
      );
      const proposals = [
        {
          option: ranked[0].option,
          label:
            sample.alternatives.length === 1
              ? 'only-alternative'
              : 'neural-top',
        },
      ];
      const others = sample.alternatives.filter(
        (option) => optionKey(option) !== optionKey(ranked[0].option),
      );
      if (others.length)
        proposals.push({
          option: others[Math.floor(rng() * others.length)],
          label: 'uniform-other',
        });
      const alternatives = [
        { option: sample.base, label: 'reference' },
        ...proposals,
      ];
      const candidateTeam = team(sample.seat);
      const branches = alternatives.map(({ option, label }) => {
        const action = actionForOption(sample.state, sample.seat, option);
        let state = step(sample.state, sample.seat, action),
          moves = 1;
        while (!terminal(state)) {
          assert.ok(++moves <= 2000, 'Counterfactual round did not terminate');
          const seat = nextSeat(state),
            options = { allowDeclarations: !declaration };
          state = step(
            state,
            seat,
            team(seat) === candidateTeam
              ? policy(state, seat, options)
              : botAction(state, seat, options),
          );
        }
        branchMoves += moves;
        return {
          label,
          action,
          features: encode(option),
          moves,
          margin: state.delta[candidateTeam] - state.delta[1 - candidateTeam],
          first: state.finish[0],
          calls: state.calls,
        };
      });
      assert.deepEqual(branches[0].action, sample.action);
      assert.equal(
        branches[0].margin,
        original.results[candidateTeam].roundMargin ??
          original.results[candidateTeam].margin,
        'Reference continuation differs from original round',
      );
      return {
        category: sample.category,
        candidateTeam,
        seat: sample.seat,
        decision: sample.decision,
        legalAlternatives: sample.alternatives.length,
        branches,
        ...(audit ? { state: sample.state } : {}),
      };
    });
  return {
    pair,
    dealSHA256: createHash('sha256')
      .update(
        declarationDeal(deck(), namespace, pair, 1)
          .map((card) => card.id)
          .join(','),
      )
      .digest('hex'),
    warmupRounds,
    prefixMoves,
    declaration,
    original,
    decisions,
    eligible: Object.fromEntries(counts),
    samples,
    branchMoves,
  };
}
