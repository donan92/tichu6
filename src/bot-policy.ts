import { botAction, BOT_POLICY_VERSION } from './game.js';
import type { GameAction, RoundState } from './types';

export type BotPolicy = Readonly<{
  version: string;
  action: (
    state: RoundState,
    seat: number,
    options?: { allowDeclarations?: boolean },
  ) => GameAction;
}>;

// Application policy entry point. The engine's botAction remains the incumbent
// and supports research strategy injection independently of future model releases.
export const botPolicy: BotPolicy = Object.freeze({
  version: BOT_POLICY_VERSION,
  action: botAction,
});
