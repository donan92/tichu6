import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';

const [beforePath, afterPath, specPath, outputPath] = process.argv
  .slice(2)
  .map((p) => resolve(p));
const read = (path) => JSON.parse(readFileSync(path));
const hash = (raw) => createHash('sha256').update(raw).digest('hex');
const spec = read(specPath),
  modelBytes = readFileSync(spec.path),
  model = JSON.parse(modelBytes);
const runtimes = [];
for (const [name, root] of [
  ['before', beforePath],
  ['indexed', afterPath],
]) {
  const sources = read(resolve(root, 'sources.json'));
  for (const [file, expected] of Object.entries(sources))
    assert.equal(hash(readFileSync(resolve(root, file))), expected);
  const load = (file) => import(pathToFileURL(resolve(root, file)));
  const engine = await load('src/game.js');
  const network = await load('research/day-program/neural-policy.js');
  runtimes.push({
    name,
    sources,
    engine,
    simulation: (await load('research/day-program/simulation.mjs'))
      .simulatePair,
    generate: (await load('research/day-program/choice-data.mjs'))
      .generateChoices,
    chooserFactory: network.neuralChooser(
      model,
      spec.parameters,
      spec.threshold,
    ),
    policy: network.neuralPolicy(model, spec.parameters, spec.threshold),
  });
}
const [before, indexed] = runtimes;
assert.deepEqual(Object.keys(before.sources), Object.keys(indexed.sources));
assert.deepEqual(
  Object.keys(before.sources).filter(
    (name) => before.sources[name] !== indexed.sources[name],
  ),
  ['src/game.js'],
);
const { declarationDeal } = await import(
  pathToFileURL(resolve(beforePath, 'research/bots/verify-declarations.mjs'))
);
const cards = before.engine.deck();
const pick = (rank, count) =>
  cards.filter((card) => !card.special && card.rank === rank).slice(0, count);
const tops = [
  null,
  before.engine.classify(pick(7, 1)),
  before.engine.classify(pick(8, 2)),
  before.engine.classify(pick(9, 4)),
  before.engine.classify([cards.find((card) => card.special === 'dragon')]),
  before.engine.classify(
    [cards.find((card) => card.special === 'phoenix')],
    before.engine.classify(pick(12, 1)),
  ),
];
let queries = 0;
for (let game = 0; game < 512; game++) {
  const hand = declarationDeal(
    cards,
    'day-suit-index-query-engineering',
    game,
    1,
  ).slice(0, game % 19);
  for (const top of tops)
    for (const wish of [null, 2, 7, 14]) {
      assert.deepEqual(
        indexed.engine.legalPlays(hand, top, wish),
        before.engine.legalPlays(hand, top, wish),
      );
      queries++;
    }
}
let matches = 0,
  stressRounds = 0,
  moves = 0;
const traces = [];
for (const scenario of ['team', 'mixed', 'duo', 'small', 'large']) {
  const stress = ['small', 'large'].includes(scenario),
    pairs = stress ? 6 : 4;
  for (let pair = 0; pair < pairs; pair++) {
    const run = (runtime) =>
      runtime.simulation({
        namespace: `day-suit-index-trace-engineering:${scenario}`,
        pair,
        parameters: spec.parameters,
        mode: stress ? 'round' : 'match',
        scenario: stress ? 'team' : scenario,
        declaration: stress ? scenario : null,
        actionForCandidate: runtime.policy,
        fastHistory: true,
      });
    const expected = run(before),
      actual = run(indexed);
    assert.deepEqual(actual, expected);
    if (stress) stressRounds += 2;
    else matches += 2;
    moves += expected.results.reduce((sum, row) => sum + row.moves, 0);
    traces.push({
      scenario,
      pair,
      hashes: expected.results.map((row) => row.traceSHA256),
    });
  }
}
const games = [0, 17, 34, 51, 68, 85, 102, 119],
  runs = [],
  expected = new Map();
for (const runtime of runtimes)
  runtime.generate({
    namespace: 'day-suit-index-warmup',
    game: 1,
    parameters: spec.parameters,
    chooserFactory: runtime.chooserFactory,
    fastHistory: true,
  });
for (const runtime of [before, indexed, indexed, before]) {
  const started = performance.now();
  let transitions = 0,
    branches = 0;
  for (const game of games) {
    const data = runtime.generate({
      namespace: 'day-suit-index-data-engineering',
      game,
      parameters: spec.parameters,
      chooserFactory: runtime.chooserFactory,
      fastHistory: true,
    });
    const digest = hash(JSON.stringify(data));
    if (!expected.has(game)) expected.set(game, digest);
    else
      assert.equal(
        digest,
        expected.get(game),
        'Changed choice groups/rows/actions/outcomes',
      );
    transitions += data.moves + data.prefixMoves + data.branchMoves;
    branches += data.branches;
  }
  runs.push({
    runtime: runtime.name,
    elapsedMs: performance.now() - started,
    games: games.length,
    transitions,
    branches,
  });
}
const mean = (name) =>
  runs
    .filter((run) => run.runtime === name)
    .reduce((sum, run) => sum + run.elapsedMs, 0) / 2;
const result = {
  scope:
    'Engineering parity and ABBA generation timing under concurrent training; not a strength comparison',
  modelSHA256: hash(modelBytes),
  engineSHA256: Object.fromEntries(
    runtimes.map((runtime) => [runtime.name, runtime.sources['src/game.js']]),
  ),
  queries,
  matches,
  stressRounds,
  traceMovesPerEngine: moves,
  traces,
  exactChoiceGroups: true,
  choiceHashes: Object.fromEntries(expected),
  runs,
  speedup: mean('before') / mean('indexed'),
};
writeFileSync(outputPath, JSON.stringify(result, null, 2) + '\n', {
  flag: 'wx',
});
console.log(
  JSON.stringify({
    queries,
    matches,
    stressRounds,
    traceMovesPerEngine: moves,
    speedup: result.speedup,
    runs,
  }),
);
