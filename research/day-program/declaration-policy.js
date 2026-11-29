import { legalPlays, partners } from '../../src/game.js';
import { assessTichuHand } from '../../src/bot-declaration.js';

/** Research-only natural-call calibration. The production advisor is unchanged. */
export function calibratedPolicy(action, thresholds) {
  if (
    typeof action !== 'function' ||
    !thresholds ||
    Object.keys(thresholds).toSorted().join(',') !== 'large,small' ||
    !Object.values(thresholds).every(
      (value) => Number.isFinite(value) && value >= 0 && value <= 20,
    )
  )
    throw TypeError('Invalid declaration calibration');
  const limits = { ...thresholds };
  return (state, seat, { allowDeclarations = true } = {}) => {
    const fallback = () => action(state, seat, { allowDeclarations: false });
    if (
      !allowDeclarations ||
      state.calls[seat] ||
      state.played[seat] ||
      state.finish.length ||
      state.dogPending === seat ||
      !['grand', 'play'].includes(state.phase)
    )
      return fallback();
    const kind = state.phase === 'grand' ? 'large' : 'small';
    if (kind === 'large' && state.ready[seat]) return fallback();
    const hand =
      kind === 'large'
        ? state.hands[seat].filter((card) =>
            state.first[seat].includes(card.id),
          )
        : state.hands[seat];
    let finishing = false;
    if (kind === 'small') {
      const desired = state.wish ? legalPlays(hand, state.top, state.wish) : [];
      const options = desired.length ? desired : legalPlays(hand, state.top);
      if (!options.length) return fallback();
      finishing = options.some((option) => option.cards.length === hand.length);
    }
    const assessment = assessTichuHand(hand, {
      kind,
      legalPlays,
      partnerCalled: partners(seat).some((partner) => state.calls[partner]),
    });
    if (!assessment) return fallback();
    const { controls, weightedPlays, hasDog, partnerPenalty, estimatedPlays } =
      assessment;
    const controlled =
      controls >= limits[kind] + partnerPenalty &&
      controls >= weightedPlays - 1 + Number(hasDog) + partnerPenalty;
    const nearlyMade =
      kind === 'small' &&
      !hasDog &&
      estimatedPlays <= 3 &&
      controls >= Math.max(1, estimatedPlays - 1) + partnerPenalty;
    const call = controlled || nearlyMade || finishing;
    if (kind === 'large') return { type: 'grand', call };
    return call ? { type: 'tichu' } : fallback();
  };
}
