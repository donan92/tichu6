// Preserve the frozen v0.8.5 strategy; adapt only obsolete recipient legality.
import { recipientSeats } from '../../src/game.js';
import { botAction as frozenAction } from './baseline.js';

export function legacyCompatibleAction(state, seat) {
  const action = frozenAction(state, seat);
  const kind =
    action.type === 'play' && action.ids.length === 1 && action.ids[0] === 'dog'
      ? 'dog'
      : action.type === 'collect' && state.top?.cards[0]?.special === 'dragon'
        ? 'dragon'
        : null;
  if (!kind) return action;
  const recipients = recipientSeats(state, seat, kind);
  return recipients.includes(action.target)
    ? action
    : { ...action, target: recipients[0] };
}
