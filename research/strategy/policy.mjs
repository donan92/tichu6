// User-informed research policy. Not imported by the live game or frozen runs.
import {
  botAction,
  classify,
  legalPlays,
  partners,
  points,
  team,
} from '../../src/game.js';

/** Minimum partitions over representative legal groups; bounded search. */
export function handPlan(hand) {
  const shapes = legalPlays(hand);
  const bits = new Map(hand.map((c, i) => [c.id, 1 << i]));
  const mask = (cards) => cards.reduce((m, c) => m | bits.get(c.id), 0);
  const groups = [...new Set(shapes.map((o) => mask(o.cards)))];
  const byBit = hand.map((_, i) => groups.filter((m) => m & (1 << i)));
  const memo = new Map([[0, 0]]);
  let bounded = false;
  const count = (m) => {
    let n = 0;
    for (; m; m &= m - 1) n++;
    return n;
  };
  const greedy = (m) => {
    let result = 0;
    for (const g of [...groups].sort((a, b) => count(b) - count(a))) {
      if ((m & g) === g) {
        m ^= g;
        result++;
      }
    }
    return result + count(m);
  };
  const solve = (m) => {
    if (memo.has(m)) return memo.get(m);
    if (memo.size >= 8192) {
      bounded = true;
      return greedy(m);
    }
    const first = 31 - Math.clz32(m & -m);
    let best = count(m);
    for (const g of byBit[first])
      if ((m & g) === g) best = Math.min(best, 1 + solve(m ^ g));
    memo.set(m, best);
    return best;
  };
  const all = (1 << hand.length) - 1;
  return {
    shapes,
    mask,
    all,
    turns: solve,
    get bounded() {
      return bounded;
    },
  };
}

export function exchangeForTeam(s, seat) {
  const hand = s.hands[seat],
    plan = handPlan(hand),
    counts = new Map();
  for (const c of hand)
    if (!c.special) counts.set(c.rank, (counts.get(c.rank) || 0) + 1);
  const bombs = new Set(
    plan.shapes
      .filter((o) => o.play.bomb)
      .flatMap((o) => o.cards.map((c) => c.id)),
  );
  const chosen = [];
  const recipients = partners(seat)
    .map((to, index) => ({ to, index }))
    .sort(
      (a, b) => Number(Boolean(s.calls[b.to])) - Number(Boolean(s.calls[a.to])),
    );
  for (const { to, index } of recipients) {
    const cost = (c) => {
      let value = bombs.has(c.id) ? 150 : 0;
      value +=
        (plan.turns(plan.all ^ plan.mask([c])) - plan.turns(plan.all)) * 12;
      if (c.special === 'dog') return value + 100;
      if (c.special === 'mahjong') return value + 70;
      if (s.calls[to]) {
        if (c.special === 'phoenix') return value - 60;
        if (c.special === 'dragon') return value - 45;
        return value - c.rank * 3 - (c.rank === 14 ? 35 : 0);
      }
      if (c.special) return value + 100;
      value += counts.get(c.rank) === 1 ? 0 : 30;
      value += Math.max(0, 8 - c.rank) * 5;
      value += c.rank >= 13 ? 15 : 0;
      return value;
    };
    const options = hand
      .filter((c) => !chosen.includes(c.id))
      .map((c) => ({ card: c, cost: cost(c) }))
      .sort((a, b) => a.cost - b.cost || a.card.id.localeCompare(b.card.id));
    chosen[index] = options[0].card.id;
  }
  return { type: 'exchange', ids: chosen };
}

function teamShapeEvidence(history, seat, kind) {
  let evidence = 0;
  for (const e of history.slice(-128)) {
    if (e.seat === seat || team(e.seat) !== team(seat)) continue;
    if (e.type === 'play' && e.cards && classify(e.cards)?.kind === kind)
      evidence -= 1;
    // Passing on a teammate is often deliberate, not inability to respond.
    if (
      e.type === 'pass' &&
      e.top?.kind === kind &&
      e.last != null &&
      team(e.last) !== team(seat)
    )
      evidence += 1;
  }
  return Math.max(-2, Math.min(2, evidence));
}

export function teamStrategy(s, seat, history = []) {
  if (s.phase === 'exchange') return exchangeForTeam(s, seat);
  if (s.phase !== 'play') return botAction(s, seat);
  const hand = s.hands[seat],
    plan = handPlan(hand);
  const wished = s.wish ? legalPlays(hand, s.top, s.wish) : [];
  let options = wished.length ? wished : legalPlays(hand, s.top);
  if (!options.length) return { type: 'pass' };
  const finish = options.find((o) => o.cards.length === hand.length);
  const target =
    partners(seat)
      .filter((i) => s.hands[i].length)
      .sort(
        (a, b) =>
          Number(Boolean(s.calls[b])) - Number(Boolean(s.calls[a])) ||
          s.hands[a].length - s.hands[b].length,
      )[0] ?? partners(seat)[0];
  const action = (o) => ({
    type: 'play',
    ids: o.cards.map((c) => c.id),
    phoenixRank: o.play.phoenixRank ?? null,
    target,
    wish: 14,
  });
  if (finish) return action(finish);
  if (s.top && !wished.length && team(s.last) === team(seat))
    return { type: 'pass' };
  const urgent = s.hands.some(
    (h, i) => team(i) !== team(seat) && h.length > 0 && h.length <= 2,
  );
  const bombs = plan.shapes
    .filter((o) => o.play.bomb)
    .map((o) => plan.mask(o.cards));
  if (s.top && !wished.length && !urgent && points(s.pile) < 10)
    options = options.filter((o) => !o.play.bomb);
  const score = (o) => {
    const used = plan.mask(o.cards);
    let value = plan.turns(plan.all ^ used) * 22;
    if (!o.play.bomb && bombs.some((b) => (b & used) !== 0 && (b & used) !== b))
      value += 100;
    if (o.play.bomb) value += s.top ? 30 : 40;
    // The triple controls a full house. An A pair is not a high full house.
    if (o.play.kind === 'fullhouse')
      value += o.cards
        .filter((c) => !c.special && c.rank >= 13 && c.rank !== o.play.power)
        .reduce((sum, c) => sum + (c.rank === 14 ? 24 : 12), 0);
    const strength =
      o.play.kind === 'single' && o.cards[0].special === 'dragon'
        ? 1
        : Math.max(0, Math.min(1, (o.play.power - 10) / 4));
    const spent = o.cards.reduce(
      (n, c) =>
        n +
        (c.special === 'phoenix'
          ? 18
          : c.special === 'dragon'
            ? 16
            : c.rank === 14
              ? 10
              : c.rank === 13
                ? 4
                : 0),
      0,
    );
    value += spent * (o.play.power >= 13 ? 0.25 : 1);
    value -= strength * (s.top ? (urgent ? 28 : 12) : 6);
    if (
      o.play.kind === 'single' &&
      o.cards[0].special === 'phoenix' &&
      o.play.power <= 14 &&
      !urgent
    )
      value += 50;
    if (!s.top) {
      value += teamShapeEvidence(history, seat, o.play.kind) * 2;
      if (o.play.kind === 'dog') value -= 16;
      if (o.play.kind === 'single' && o.play.power >= 13 && hand.length > 3)
        value += 10;
    }
    return value;
  };
  const scored = options
    .map((o, index) => ({ o, index, value: score(o) }))
    .sort((a, b) => a.value - b.value || a.index - b.index);
  if (!scored.length) return { type: 'pass' };
  const passCost = plan.turns(plan.all) * 22 + (urgent ? 100 : 7);
  if (s.top && !wished.length && scored[0].value > passCost)
    return { type: 'pass' };
  return action(scored[0].o);
}
