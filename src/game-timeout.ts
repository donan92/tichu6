import { act, recipientSeats } from './game.js';
import { botPolicy } from './bot-policy.ts';
import type { GameAction, RoundState } from './types';

export function dueAction(
  state: RoundState,
  now = Date.now(),
): { seat: number; action: GameAction } | null {
  if (state.deadline == null || now < state.deadline) return null;
  if (state.phase === 'grand' || state.phase === 'exchange') {
    const seat =
      state.phase === 'grand'
        ? state.ready.findIndex((ready) => !ready)
        : state.exchanges.findIndex((cards) => !cards);
    if (seat < 0) return null;
    return {
      seat,
      action:
        state.phase === 'grand'
          ? { type: 'grand', call: false }
          : botPolicy.action(state, seat),
    };
  }
  if (state.phase === 'trick' && state.last != null)
    return {
      seat: state.last,
      action: {
        type: 'collect',
        target: recipientSeats(state, state.last, 'dragon').includes(
          state.dragonTarget ?? -1,
        )
          ? state.dragonTarget
          : recipientSeats(state, state.last, 'dragon')[0],
      },
    };
  if (state.phase !== 'play' || state.turn == null) return null;
  const seat = state.turn;
  try {
    act(state, seat, { type: 'pass' });
    return { seat, action: { type: 'pass' } };
  } catch {
    // A lead or an enforceable wish cannot be passed under the game rules.
    return {
      seat,
      action: botPolicy.action(state, seat, { allowDeclarations: false }),
    };
  }
}
