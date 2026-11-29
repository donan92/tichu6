import { botAction } from '../../src/game.js';
import { chooseCopyAwareOption } from './strategy.js';

// The shared evaluation harness calls this hook for every candidate action.
// This is a deterministic rule-policy repair, not a learned declaration model.
export const learnedSmallAction = (state, seat) =>
  botAction(state, seat, { chooseOption: chooseCopyAwareOption });
