import { runEvaluation } from '../declaration-integration/evaluate.mjs';

await runEvaluation({
  prefix: 'six-t-duplicate-combination-repair-2026-11-29',
  candidateUrl: new URL('./candidate.js', import.meta.url).href,
  extraSources: [
    'research/duplicate-plan/PLAN.md',
    'research/duplicate-plan/strategy.js',
    'research/duplicate-plan/candidate.js',
    'research/duplicate-plan/evaluate.mjs',
  ],
});
