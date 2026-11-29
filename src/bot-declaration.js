// Rule-based declaration advice, not a learned model or a winning probability.
// The control weights and 5.5/7 thresholds originate in research/bots/candidate.js.
// Unlike that research counter, overlapping bomb alternatives do not add strength.
const THRESHOLDS = { large: 5.5, small: 7 };

const canonical = (hand) =>
  [...hand].sort(
    (a, b) => a.rank - b.rank || a.suit - b.suit || a.id.localeCompare(b.id),
  );

function take(hand, option) {
  const ids = new Set(option.cards.map((card) => card.id));
  return hand.filter((card) => !ids.has(card.id));
}

function largest(options) {
  return [...options].sort(
    (a, b) => b.cards.length - a.cards.length || a.play.power - b.play.power,
  )[0];
}

/**
 * A heuristic, disjoint hand plan. Re-enumerating the remainder lets both
 * physical copies form separate bombs/pairs without counting overlapping plays.
 * Bombs stay intact; other groups use the gentle scorer's size-first ordering
 * and low-power penalties. This is an estimate, not an optimal hand partition.
 * The engine's legalPlays is injected to avoid importing the engine cyclically.
 */
export function assessTichuHand(
  hand,
  { kind, legalPlays, partnerCalled = false },
) {
  const expected = kind === 'large' ? 10 : kind === 'small' ? 18 : 0;
  // Check length before inspecting cards: passing the full 18-card Large hand
  // must fail closed instead of reading the eight cards not revealed yet.
  if (!expected || hand.length !== expected || typeof legalPlays !== 'function')
    return null;
  if (
    new Set(hand.map((card) => card.id)).size !== hand.length ||
    hand.some(
      (card) =>
        typeof card.id !== 'string' ||
        !Number.isInteger(card.rank) ||
        card.rank < 0 ||
        card.rank > 16,
    )
  )
    return null;

  let remaining = canonical(hand);
  let estimatedPlays = 0;
  let weightedPlays = 0;
  let independentBombs = 0;
  let controls = 0;
  // Count each physical control only once: an Ace inside a reserved bomb is
  // not also available as an independent Ace single.
  while (remaining.length) {
    const bomb = largest(
      legalPlays(remaining).filter((option) => option.play.bomb),
    );
    if (!bomb) break;
    remaining = take(remaining, bomb);
    independentBombs++;
    controls += 2;
    estimatedPlays++;
    weightedPlays += 1;
  }
  controls += remaining.filter(
    (card) => card.rank === 14 || card.special === 'dragon',
  ).length;
  controls +=
    Number(remaining.some((card) => card.special === 'phoenix')) * 1.5;
  const hasDog = remaining.some((card) => card.special === 'dog');
  while (remaining.length) {
    const group = largest(
      legalPlays(remaining).filter((option) => option.cards.length > 1),
    );
    if (!group) break;
    remaining = take(remaining, group);
    estimatedPlays++;
    weightedPlays += 1 + Math.max(0, 12 - group.play.power) * 0.025;
  }
  const looseLowCards = remaining.filter((card) => card.rank < 12).length;
  for (const card of remaining) {
    estimatedPlays++;
    weightedPlays += 1 + Math.max(0, 12 - card.rank) * 0.035;
  }
  // Dog hands need a lead and then give it away. They do not qualify for the
  // nearly-made shortcut, and carry an extra lead cost in the ordinary path.
  const leadCost = weightedPlays - 1 + Number(hasDog);
  const partnerPenalty = partnerCalled ? 2 : 0;
  const controlled =
    controls >= THRESHOLDS[kind] + partnerPenalty &&
    controls >= leadCost + partnerPenalty;
  const nearlyMade =
    kind === 'small' &&
    !hasDog &&
    estimatedPlays <= 3 &&
    controls >= Math.max(1, estimatedPlays - 1) + partnerPenalty;
  return {
    recommended: controlled || nearlyMade,
    controls,
    estimatedPlays,
    weightedPlays,
    independentBombs,
    looseLowCards,
    hasDog,
    partnerPenalty,
  };
}

/**
 * Bot timing is narrower than engine legality: Small is considered only after
 * exchange. Callers must still use act() to enforce actual game authorization.
 * Omitted timing context means hand advice only; no other player's cards enter.
 */
export function shouldDeclareTichu(hand, context) {
  const {
    kind,
    phase = kind === 'large' ? 'grand' : 'play',
    ownCall = 0,
    hasPlayed = false,
    ready = false,
    firstOutDecided = false,
  } = context;
  if (
    ownCall ||
    hasPlayed ||
    firstOutDecided ||
    (kind === 'large' && (phase !== 'grand' || ready)) ||
    (kind === 'small' && phase !== 'play')
  )
    return false;
  const assessment = assessTichuHand(hand, context);
  // Only the engine caller can establish that the whole hand beats the current
  // table and satisfies a wish. A low control score must not hide that option.
  return Boolean(
    assessment &&
    (assessment.recommended || (kind === 'small' && context.immediateFinish)),
  );
}
