import { neuralPolicy } from '../research/day-program/neural-policy.js';
import { decodePackedNetwork } from './bot-network.ts';
import type { BotPolicy } from './bot-policy.ts';

export type BundledNeuralPolicy = Readonly<{
  version: string;
  packed: unknown;
  parameters: readonly number[];
  threshold: number;
  declarations?: Readonly<{ large: number; small: number }>;
}>;

/** Build once from a reviewed bundled artifact, never from a transport message.
 * Reuse the evaluated inference implementation without rewriting its arithmetic.
 * This factory alone does not activate a model in the application.
 */
export function createBundledNeuralPolicy(
  specification: BundledNeuralPolicy,
): BotPolicy {
  if (!/^[a-z0-9][a-z0-9.-]{0,95}$/.test(specification.version))
    throw new TypeError('Invalid bundled policy version');
  const action = neuralPolicy(
    decodePackedNetwork(specification.packed),
    [...specification.parameters],
    specification.threshold,
    specification.declarations,
  );
  return Object.freeze({ version: specification.version, action });
}
