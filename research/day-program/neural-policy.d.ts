import type { BotStrategy } from '../../src/game.js';
import type { PortableNetwork } from '../../src/bot-network.ts';
import type { BotPolicy } from '../../src/bot-policy.ts';
import type { RoundState } from '../../src/types';

/** Declaration boundary for the regression-tested portable JavaScript runtime. */
export function predictor(
  model: PortableNetwork,
): (features: number[]) => number;
export function neuralChooser(
  model: PortableNetwork,
  parameters: number[],
  threshold?: number,
): (state: RoundState, seat: number) => BotStrategy;
export function neuralPolicy(
  model: PortableNetwork,
  parameters: number[],
  threshold?: number,
  declarations?: Readonly<{ large: number; small: number }>,
): BotPolicy['action'];
