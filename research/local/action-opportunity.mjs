import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { act, botAction, legalPlays, team } from '../../src/game.js';
import { simulatePair } from '../day-program/simulation.mjs';
import { simulationAct } from '../day-program/simulation-act.js';
import { nextSeat } from '../day-program/choice-data.mjs';

const key = (action) =>
  action.type + ':' + [...(action.ids ?? [])].sort().join(',');
const terminal = (s) => ['roundEnd', 'matchEnd'].includes(s.phase);
const hash = (text) => createHash('sha256').update(text).digest('hex');

/** Only own hand/public game constraints enumerate alternatives; no outcomes. */
export function alternatives(state, seat, baseline, options = {}) {
  if (
    state.phase !== 'play' ||
    state.turn !== seat ||
    state.dogPending != null ||
    !['pass', 'play'].includes(baseline.type)
  )
    return [];
  const result = [];
  if (baseline.type === 'play') {
    try {
      act(state, seat, { type: 'pass' });
      result.push({ kind: 'pass', action: { type: 'pass' } });
    } catch (error) {
      assert.ok(['error.leadPass', 'error.wishPass'].includes(error.code));
    }
  }
  if (!state.top) return result;
  let offered = [];
  botAction(state, seat, {
    ...options,
    chooseOption: (_h, _s, choices) => {
      offered = choices;
      return choices[0];
    },
  });
  const offeredKeys = new Set(
    offered.map((o) => key({ type: 'play', ids: o.cards.map((c) => c.id) })),
  );
  const desired = state.wish
    ? legalPlays(state.hands[seat], state.top, state.wish)
    : [];
  const legal = desired.length
    ? desired
    : legalPlays(state.hands[seat], state.top);
  for (const o of legal.filter((o) => o.play.bomb)) {
    const action = { type: 'play', ids: o.cards.map((c) => c.id) };
    if (key(action) === key(baseline) || offeredKeys.has(key(action))) continue;
    act(state, seat, action); // Engine is the authority, including wish constraints.
    result.push({ kind: 'bomb', action });
  }
  return result;
}

export function finishBranch(state, seat, action, policy, deadline = Infinity) {
  let branch = simulationAct(state, seat, action),
    moves = 1;
  while (!terminal(branch)) {
    assert.ok(++moves <= 2000, 'Branch exceeded move bound');
    if (Date.now() >= deadline) throw Error('Exploration deadline');
    const next = nextSeat(branch);
    branch = simulationAct(branch, next, policy(branch, next));
  }
  const side = team(seat);
  return {
    margin: branch.delta[side] - branch.delta[1 - side],
    ownFirst: Number(branch.finish[0] === seat),
    teamFirst: Number(team(branch.finish[0]) === side),
    moves,
  };
}

export function declarationForPair(pair) {
  return [null, 'small', 'large'][Math.floor(pair / 6) % 3];
}

export function explorePair({ namespace, pair, policy, deadline = Infinity }) {
  const declaration = declarationForPair(pair);
  const samples = new Map(),
    opportunities = { pass: 0, bomb: 0 };
  const caller = pair % 6;
  // Match the forced-declaration continuation to the sampled source trajectory.
  const continuation = (s, seat) =>
    policy(s, seat, { allowDeclarations: !declaration });
  simulatePair({
    namespace,
    pair,
    declaration,
    fastHistory: true,
    actionForOpponent: policy,
    actionForCandidate(state, seat, options) {
      if (Date.now() >= deadline) throw Error('Exploration deadline');
      const baseline = policy(state, seat, options);
      const choices = alternatives(state, seat, baseline, options);
      for (const kind of ['pass', 'bomb']) {
        const available = choices.filter((x) => x.kind === kind);
        if (!available.length) continue;
        opportunities[kind]++;
        const side = team(seat);
        // Min-hash reservoir: one situation/kind/team, selected before rollouts.
        const identity = JSON.stringify({
          pair,
          seat,
          log: state.log,
          hand: state.hands[seat].map((c) => c.id),
        });
        const priority = hash(namespace + identity + kind);
        const slot = side + ':' + kind;
        if (!samples.has(slot) || priority < samples.get(slot).priority) {
          const action = available.toSorted((a, b) =>
            hash(priority + key(a.action)).localeCompare(
              hash(priority + key(b.action)),
            ),
          )[0].action;
          samples.set(slot, { priority, state, seat, baseline, action, kind });
        }
      }
      return baseline;
    },
  });
  const rows = [];
  for (const sample of samples.values()) {
    const { state, seat, baseline, action, kind } = sample;
    const before = JSON.stringify(state);
    const reference = finishBranch(
      state,
      seat,
      baseline,
      continuation,
      deadline,
    );
    const alternative = finishBranch(
      state,
      seat,
      action,
      continuation,
      deadline,
    );
    assert.equal(
      JSON.stringify(state),
      before,
      'Counterfactual mutated source',
    );
    rows.push({
      kind,
      seat,
      declaration: declaration ?? 'natural',
      callerRole: declaration
        ? seat === caller
          ? 'own'
          : team(seat) === team(caller)
            ? 'teammate'
            : 'opponent'
        : 'none',
      teammateLead: state.last != null && team(state.last) === team(seat),
      opponentNearFinish: state.hands.some(
        (h, i) => team(i) !== team(seat) && h.length > 0 && h.length <= 2,
      ),
      reference,
      alternative,
      delta: alternative.margin - reference.margin,
    });
  }
  return { pair, declaration: declaration ?? 'natural', opportunities, rows };
}

export function summarize(rows) {
  const groups = {};
  for (const pair of rows)
    for (const kind of ['pass', 'bomb']) {
      const group = (groups[pair.declaration + ':' + kind] ??= {
        sourceRounds: 0,
        opportunities: 0,
        samples: 0,
        improved: 0,
        worsened: 0,
        sumDelta: 0,
        positiveDelta: 0,
      });
      group.sourceRounds += 2;
      group.opportunities += pair.opportunities[kind];
      for (const sample of pair.rows.filter((x) => x.kind === kind)) {
        group.samples++;
        group.improved += Number(sample.delta > 0);
        group.worsened += Number(sample.delta < 0);
        group.sumDelta += sample.delta;
        group.positiveDelta += Math.max(0, sample.delta);
      }
    }
  for (const g of Object.values(groups)) {
    g.meanDelta = g.samples ? g.sumDelta / g.samples : null;
    g.hindsightPositiveGain = g.samples ? g.positiveDelta / g.samples : null;
  }
  return {
    groups,
    sourceRounds: rows.length * 2,
    scope:
      'Exploratory actual-hidden-deal rollouts, not achievable policy strength. Forced calls are stress cases, not natural frequencies. Outcomes are team ROUND score margins, not full-match wins. Positive-only gain uses hindsight. No model promotion.',
    nextStep:
      'Check coverage, then train/evaluate a public-information policy on fresh splits before claiming improvement.',
    deploymentAuthorized: false,
  };
}
