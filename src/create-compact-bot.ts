import { createChooser } from '../research/day-program/policy.js';
import { botAction } from './game.js';
import type { BotPolicy } from './bot-policy';

/** Inactive adapter for the frozen compact finalist; no transport configuration. */
export function createCompactPolicy(
  version: string,
  parameters: readonly number[],
): BotPolicy {
  if (!/^[a-z0-9][a-z0-9.-]{0,95}$/.test(version))
    throw new TypeError('Invalid bundled policy version');
  const chooseOption = createChooser([...parameters]);
  return Object.freeze({
    version,
    action: (state, seat, { allowDeclarations = true } = {}) =>
      botAction(state, seat, { chooseOption, allowDeclarations }),
  });
}
