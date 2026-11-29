// LOCAL RESEARCH ONLY. No production binding, player data or credentials.
import { act, botAction } from '../../src/game.js';
import { createChooser } from './policy.js';
import { neuralPolicy } from './neural-policy.js';

export function createWorkerProbe(fixtures, specifications) {
  let policies;
  return {
    fetch(request) {
      const url = new URL(request.url);
      if (!['localhost', '127.0.0.1'].includes(url.hostname))
        return new Response('Local benchmark only', { status: 403 });
      const index = Number(url.searchParams.get('policy'));
      if (
        !Number.isInteger(index) ||
        index < 0 ||
        index >= specifications.length
      )
        return new Response('Invalid policy', { status: 400 });
      const initializationStart = performance.now();
      const cold = !policies;
      policies ??= specifications.map((specification) => {
        if (specification.kind === 'neural')
          return neuralPolicy(
            specification.model,
            specification.parameters,
            specification.threshold,
          );
        const chooseOption = createChooser(specification.parameters);
        return (state, seat) => botAction(state, seat, { chooseOption });
      });
      const initializationMs = performance.now() - initializationStart;
      const rows = fixtures.map(({ id, state, seat }) => {
        const start = performance.now();
        const action = policies[index](state, seat);
        const elapsedMs = performance.now() - start;
        // Legality is checked separately from inference timing.
        act(state, seat, action);
        return { id, action, elapsedMs };
      });
      return Response.json({ cold, initializationMs, rows });
    },
  };
}
