import { createBundledNeuralPolicy } from './create-neural-bot.ts';
import packed from './bot-model-network.json' with { type: 'json' };
import type { GameAction, RoundState } from './types';

export type BotPolicy = Readonly<{
  version: string;
  action: (
    state: RoundState,
    seat: number,
    options?: { allowDeclarations?: boolean },
  ) => GameAction;
}>;

// Reviewed release candidate. The engine's botAction remains the independent
// incumbent reference. Deployment requires the separate final confirmation gate.
export const botPolicySpecification = Object.freeze({
  version: 'neural-choice-4027ff645df1fc5d-t10-v1',
  packed,
  parameters: Object.freeze([
    1.6030659377096614, 3.1619068668125525, 3.5640611437272103,
    279.46010403560786, 93.13313379322823, 131.40548736767374,
    -0.7114988202491452, -64.46692211150847, 0.0958042330166671,
  ]),
  threshold: 10,
});

export const botPolicy: BotPolicy = createBundledNeuralPolicy(
  botPolicySpecification,
);
