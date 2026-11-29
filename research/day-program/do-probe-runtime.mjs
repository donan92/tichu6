// LOCAL RESEARCH ONLY: real application executor/DO, synthetic fixtures, no live bindings.
import { RoomEngine } from '../../server/game/room-engine.ts';
import { GameExecutor } from '../../server/game/executor.ts';
import { botAction, BOT_POLICY_VERSION } from '../../src/game.js';
import { neuralPolicy } from './neural-policy.js';
import { decodePackedNetwork } from '../../src/bot-network.ts';
import { botPolicy } from '../../src/bot-policy.ts';
import { createCompactPolicy } from '../../src/create-compact-bot.ts';

function instrument(policy) {
  return class extends RoomEngine {
    constructor(ctx, env) {
      const metrics = { calls: 0, elapsedMs: 0 };
      super(
        ctx,
        env,
        Object.freeze({
          version: policy.version,
          action(...args) {
            const start = performance.now();
            try {
              return policy.action(...args);
            } finally {
              metrics.calls++;
              metrics.elapsedMs += performance.now() - start;
            }
          },
        }),
      );
      this.metrics = metrics;
      this.firstProbe = true;
    }
    async fetch(request) {
      const before = await this.ctx.storage.get('last');
      const cold = this.firstProbe;
      this.firstProbe = false;
      const calls = this.metrics.calls,
        elapsed = this.metrics.elapsedMs;
      const response = await super.fetch(request);
      const after = await this.ctx.storage.get('last');
      // Observability only. All writes, validation and retry behavior are the
      // unmodified application RoomEngine's own implementation.
      const result = new Response(response.body, response);
      result.headers.set('x-probe-cold', String(Number(cold)));
      result.headers.set('x-probe-before', before?.key ?? '');
      result.headers.set('x-probe-after', after?.key ?? '');
      result.headers.set('x-probe-calls', String(this.metrics.calls - calls));
      result.headers.set(
        'x-probe-inference-ms',
        String(this.metrics.elapsedMs - elapsed),
      );
      return result;
    }
  };
}

export function createRoomEngineProbe(fixtures, specification) {
  const compact = specification.kind === 'compact';
  if (
    compact &&
    ['model', 'packed', 'threshold', 'declarations', 'applicationPolicy'].some(
      (key) => Object.hasOwn(specification, key),
    )
  )
    throw new TypeError('Compact probe must contain only compact settings');
  if (
    !compact &&
    Object.hasOwn(specification, 'model') ===
      Object.hasOwn(specification, 'packed')
  )
    throw new TypeError('Exactly one probe network representation is required');
  if (specification.applicationPolicy && specification.id !== botPolicy.version)
    throw new TypeError('Application probe policy version differs');
  const candidate = compact
    ? createCompactPolicy(specification.id, specification.parameters)
    : specification.applicationPolicy
      ? botPolicy
      : Object.freeze({
          version: specification.id,
          action: neuralPolicy(
            Object.hasOwn(specification, 'packed')
              ? decodePackedNetwork(specification.packed)
              : specification.model,
            specification.parameters,
            specification.threshold,
            specification.declarations,
          ),
        });
  const incumbent = Object.freeze({
    version: BOT_POLICY_VERSION,
    action: botAction,
  });
  return {
    CandidateEngine: instrument(candidate),
    IncumbentEngine: instrument(incumbent),
    worker: {
      async fetch(request, env) {
        const url = new URL(request.url);
        if (!['localhost', '127.0.0.1'].includes(url.hostname))
          return new Response('Local research only', { status: 403 });
        const index = Number(url.searchParams.get('fixture'));
        const name = url.searchParams.get('policy');
        const operation = url.searchParams.get('operation');
        const allowed = url.searchParams.get('allow');
        if (
          request.method !== 'GET' ||
          !Number.isInteger(index) ||
          index < 0 ||
          index >= fixtures.length ||
          !['candidate', 'incumbent'].includes(name) ||
          !['decision', 'transition', 'invalid', 'start'].includes(operation) ||
          !['true', 'false'].includes(allowed)
        )
          return new Response('Invalid probe request', { status: 400 });
        const fixture = fixtures[index],
          observations = [];
        const binding = name === 'candidate' ? env.CANDIDATE : env.INCUMBENT;
        const namespace = {
          idFromName: (id) => binding.idFromName(id),
          get: (id) => ({
            async fetch(...args) {
              const result = await binding.get(id).fetch(...args);
              observations.push({
                cold: result.headers.get('x-probe-cold') === '1',
                before: result.headers.get('x-probe-before'),
                after: result.headers.get('x-probe-after'),
                inferenceCalls: Number(result.headers.get('x-probe-calls')),
                inferenceMs: Number(result.headers.get('x-probe-inference-ms')),
              });
              return result;
            },
          }),
        };
        const policy = name === 'candidate' ? candidate : incumbent;
        const executor = new GameExecutor(namespace, policy);
        const id = `${name}:${index}`;
        let action, state, error;
        try {
          if (operation === 'start') {
            state = await executor.start(id, fixture.state);
          } else if (operation === 'invalid') {
            await executor.act(id, fixture.state, fixture.seat, {
              type: 'unknown-probe-action',
            });
          } else {
            action = await executor.bot(id, fixture.state, fixture.seat, {
              allowDeclarations: allowed === 'true',
            });
            if (operation === 'transition')
              state = await executor.act(
                id,
                fixture.state,
                fixture.seat,
                action,
              );
          }
        } catch (caught) {
          error = caught.code ?? 'unexpected-probe-error';
        }
        return Response.json({
          id,
          policy: policy.version,
          action,
          state,
          error,
          observations,
        });
      },
    },
  };
}
