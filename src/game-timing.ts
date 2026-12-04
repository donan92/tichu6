import type { GameAction, LobbyState, RoundState } from './types';
export const PREPARATION_MS = 180_000;
export const TURN_MS = 30_000;
export const OPENING_TURN_MS = 60_000;
export const TRICK_MS = 5_000;
export const BOT_PASS_MS = 1_000;
export const BOTS_ONLY_MS = 1_000;
// Stable across reconnects, unrelated declarations and Durable Object hibernation.
export function syncDeadline(
  state: LobbyState | RoundState,
  now = Date.now(),
  botsOnly = false,
) {
  if (state.phase === 'lobby') return;
  if (state.phase === 'grand' || state.phase === 'exchange') {
    const key = `${state.round}:preparation`;
    if (state.deadlineKey !== key || !Number.isFinite(state.deadline)) {
      state.deadlineKey = key;
      state.deadline = now + PREPARATION_MS;
      state.deadlineDuration = PREPARATION_MS;
    }
    return;
  }
  if (state.phase !== 'play' && state.phase !== 'trick') {
    state.deadline = null;
    state.deadlineKey = null;
    return;
  }
  const key = [
    state.round,
    state.phase,
    state.turn,
    state.last,
    state.dogPending,
    state.top?.cards.map((c) => c.id).join(','),
    state.passed.join(','),
  ].join(':');
  if (state.deadlineKey !== key || !Number.isFinite(state.deadline)) {
    state.deadlineKey = key;
    state.deadlineStartedAt = now;
    state.deadlineDuration =
      state.phase === 'trick'
        ? botsOnly
          ? BOTS_ONLY_MS
          : state.top?.cards[0]?.special === 'dragon'
            ? TURN_MS
            : TRICK_MS
        : state.dogPending == null &&
            !state.played.some(Boolean) &&
            state.turn != null &&
            state.hands[state.turn].some((card) => card.special === 'mahjong')
          ? OPENING_TURN_MS
          : TURN_MS;
    state.deadline = now + state.deadlineDuration;
    if (state.dogPending != null) {
      state.dogSelectionExpiresAt ??= state.deadline;
      state.deadline = state.dogSelectionExpiresAt;
    } else {
      delete state.dogSelectionExpiresAt;
      delete state.dogPreviousClock;
    }
    state.extensionUsed = false;
  }
}
// Bot thinking time is independent of human deadline extensions.
export function botDelay(
  state: RoundState,
  action: GameAction,
  now: number,
  ordinary = 2000,
  botsOnly = false,
) {
  const started =
    state.deadlineStartedAt ??
    (state.deadline ?? now) - (state.deadlineDuration ?? TURN_MS);
  if (botsOnly) return Math.max(0, started + BOTS_ONLY_MS - now);
  if (action.type !== 'pass' && state.phase !== 'trick') return ordinary;
  return Math.max(
    0,
    started + (action.type === 'pass' ? BOT_PASS_MS : TRICK_MS) - now,
  );
}

export function onlyBotsRemain(
  state: LobbyState | RoundState,
  bots: boolean[],
) {
  return (
    state.phase !== 'lobby' &&
    state.hands.every((hand, seat) => bots[seat] === true || hand.length === 0)
  );
}
