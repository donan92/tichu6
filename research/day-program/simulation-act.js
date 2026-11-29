import { act } from '../../src/game.js';

/** Research only: past trick archives do not affect game transitions or our policy features. */
export function simulationAct(state, seat, action) {
  const history = state.trickHistory;
  if (!history?.length) return act(state, seat, action);
  // Retain any entry used by archiveTrick's current-round/current-trick deduplication.
  // Current log, captured public cards, scores and all private game state stay intact.
  const current = history.filter(
    (entry) => entry.round === state.round && entry.trick === state.trickNumber,
  );
  return act({ ...state, trickHistory: current }, seat, action);
}
