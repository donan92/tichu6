// One fixed declaration policy versus the same play policy with calls disabled.
// This is an offline full-match check, not a policy search or deployment gate.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import {
  appendFileSync,
  closeSync,
  fsyncSync,
  mkdirSync,
  openSync,
  readFileSync,
  renameSync,
  writeFileSync,
} from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { setImmediate as yieldTurn } from 'node:timers/promises';
import { pairedStatistics } from './paired-statistics.mjs';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const NAMESPACE = 'six-t-declarations-fullmatch-v1-2026-11-26';
const ORIGINAL_DEADLINE = 1795668384678;
const SOURCE_FILES = [
  'package.json',
  'src/game.js',
  'src/messages.js',
  'src/bot-structure.js',
  'src/bot-declaration.js',
  'research/bots/verify-declarations.mjs',
  'research/bots/paired-statistics.mjs',
];
const hash = (value) => createHash('sha256').update(value).digest('hex');
const sourceHashes = () =>
  Object.fromEntries(
    SOURCE_FILES.map((name) => [name, hash(readFileSync(resolve(ROOT, name)))]),
  );

/** Both sides consume the same round-indexed deck stream, even if they end early. */
export function declarationDeal(cards, namespace, pair, round) {
  const result = cards.map((card) => ({ ...card }));
  let counter = 0;
  for (let i = result.length - 1; i > 0; i--) {
    const limit = Math.floor(4294967296 / (i + 1)) * (i + 1);
    let value;
    do {
      value = createHash('sha256')
        .update(`${namespace}:${pair}:${round}:${counter++}`)
        .digest()
        .readUInt32LE(0);
    } while (value >= limit);
    const target = value % (i + 1);
    [result[i], result[target]] = [result[target], result[i]];
  }
  return result;
}

const atomic = (path, data) => {
  const temporary = `${path}.tmp`;
  writeFileSync(temporary, JSON.stringify(data, null, 2) + '\n', {
    mode: 0o600,
  });
  renameSync(temporary, path);
};

export function declarationSummary(matches, pairs) {
  const calls = {};
  for (const kind of ['large', 'small']) {
    const results = matches.flatMap((match) =>
      match.calls.filter((call) => call.kind === kind),
    );
    const successes = results.filter((call) => call.success).length;
    calls[kind] = {
      count: results.length,
      successes,
      failures: results.length - successes,
      successRate: results.length ? successes / results.length : null,
      totalPointAdjustment: results.reduce((sum, call) => sum + call.delta, 0),
    };
  }
  const completePairs = pairs.map((pair) =>
    pair.matches.map((match) => match.margin),
  );
  return {
    completedMatches: matches.length,
    completedPairs: pairs.length,
    paired: completePairs.length >= 2 ? pairedStatistics(completePairs) : null,
    scores: {
      enabled: matches.reduce((sum, match) => sum + match.enabledScore, 0),
      disabled: matches.reduce((sum, match) => sum + match.disabledScore, 0),
    },
    matchRounds: {
      total: matches.reduce((sum, match) => sum + match.rounds, 0),
      mean: matches.length
        ? matches.reduce((sum, match) => sum + match.rounds, 0) / matches.length
        : null,
      maximum: matches.length
        ? Math.max(...matches.map((match) => match.rounds))
        : null,
    },
    declarations: calls,
  };
}

export async function verifyDeclarations(output, requestedPairs = 256) {
  if (
    !Number.isSafeInteger(requestedPairs) ||
    requestedPairs < 2 ||
    requestedPairs > 256
  )
    throw Error('Expected 2..256 mirrored pairs');
  const startedAt = Date.now();
  if (startedAt >= ORIGINAL_DEADLINE)
    throw Error('Original generation deadline reached');
  const out = resolve(output);
  mkdirSync(dirname(out), { recursive: true, mode: 0o700 });
  mkdirSync(out, { mode: 0o700 }); // Refuse to overwrite or silently resume a run.
  const sources = sourceHashes();
  for (const [name, expectedHash] of Object.entries(sources)) {
    const content = readFileSync(resolve(ROOT, name));
    assert.equal(hash(content), expectedHash, 'Source changed while freezing');
    const destination = resolve(out, 'source', name);
    mkdirSync(dirname(destination), { recursive: true, mode: 0o700 });
    writeFileSync(destination, content, { flag: 'wx', mode: 0o600 });
  }
  const engine = await import(
    pathToFileURL(resolve(out, 'source/src/game.js')).href
  );
  assert.deepEqual(
    sourceHashes(),
    sources,
    'Sources changed during module loading',
  );
  const { act, botAction, deck, newGame, startRound, team } = engine;
  const deadline = Math.min(startedAt + 300000, ORIGINAL_DEADLINE);
  const manifest = {
    namespace: NAMESPACE,
    startedAt: new Date(startedAt).toISOString(),
    deadline: new Date(deadline).toISOString(),
    originalDeadline: new Date(ORIGINAL_DEADLINE).toISOString(),
    requestedPairs,
    requestedMatches: requestedPairs * 2,
    maximumRoundsPerMatch: 80,
    maximumMovesPerRound: 2000,
    sources,
    node: process.version,
    policy: engine.BOT_POLICY_VERSION,
    comparison:
      'Same botAction; allowDeclarations true on three seats, false on the other three. Swap enabled team for each mirrored match.',
    primaryOutcome:
      'Complete-match win rate; final team score margin reported separately.',
    selection:
      'One policy and fixed thresholds. No fitting, tuning, or sealed evaluation inputs.',
    limitations:
      'One fixed opponent/play policy and synthetic deals; not evidence of human-team strength or an independent deployment confirmation.',
  };
  atomic(resolve(out, 'manifest.json'), manifest);
  const journal = openSync(resolve(out, 'events.jsonl'), 'wx', 0o600);
  const matches = [];
  const pairs = [];
  const status = {
    status: 'running',
    pid: process.pid,
    completedPairs: 0,
    completedMatches: 0,
    illegalErrors: 0,
    failures: [],
  };
  const emit = (event) => appendFileSync(journal, JSON.stringify(event) + '\n');
  const checkDeadline = () => {
    if (Date.now() >= deadline)
      throw Error('Evaluation wall-clock deadline reached');
  };
  const save = () => {
    status.updatedAt = new Date().toISOString();
    atomic(resolve(out, 'status.json'), status);
  };
  const play = (pair, enabledTeam) => {
    let state = newGame();
    const calls = [];
    const roundDeckHashes = [];
    const trajectory = createHash('sha256');
    let moves = 0;
    while (state.phase !== 'matchEnd') {
      checkDeadline();
      if (state.round >= 80) throw Error('Match exceeded 80-round bound');
      const cards = declarationDeal(deck(), NAMESPACE, pair, state.round + 1);
      const deckHash = hash(JSON.stringify(cards.map((card) => card.id)));
      roundDeckHashes.push(deckHash);
      state = startRound(state, cards);
      let roundMoves = 0;
      const declared = [];
      while (!['roundEnd', 'matchEnd'].includes(state.phase)) {
        checkDeadline();
        if (++roundMoves > 2000) throw Error('Round exceeded move bound');
        const seat =
          state.phase === 'grand'
            ? state.ready.findIndex((ready) => !ready)
            : state.phase === 'exchange'
              ? state.exchanges.findIndex((exchange) => !exchange)
              : state.phase === 'trick'
                ? state.last
                : state.turn;
        const enabled = team(seat) === enabledTeam;
        const action = botAction(state, seat, { allowDeclarations: enabled });
        if (
          action.type === 'tichu' ||
          (action.type === 'grand' && action.call)
        ) {
          assert.equal(enabled, true, 'Disabled team declared');
          declared.push({ seat, call: action.type === 'tichu' ? 100 : 200 });
        }
        trajectory.update(
          JSON.stringify({ round: state.round, seat, action }) + '\n',
        );
        try {
          state = act(state, seat, action);
        } catch (error) {
          status.illegalErrors++;
          emit({
            type: 'illegal-action',
            pair,
            enabledTeam,
            round: state.round,
            seat,
            action,
            error: String(error),
          });
          throw error;
        }
      }
      moves += roundMoves;
      assert.equal(
        state.callResults.length,
        declared.length,
        'Declaration result count differs',
      );
      const roundCalls = state.callResults.map((result) => {
        assert.ok(
          declared.some(
            (entry) => entry.seat === result.seat && entry.call === result.call,
          ),
        );
        assert.equal(team(result.seat), enabledTeam);
        assert.equal(result.success, result.seat === state.finish[0]);
        assert.equal(result.delta, result.success ? result.call : -result.call);
        return {
          ...result,
          round: state.round,
          kind: result.call === 200 ? 'large' : 'small',
        };
      });
      calls.push(...roundCalls);
      emit({
        type: 'round',
        pair,
        enabledTeam,
        round: state.round,
        deckHash,
        moves: roundMoves,
        delta: state.delta,
        scores: state.scores,
        calls: roundCalls,
      });
    }
    assert.ok(
      Math.max(...state.scores) >= 1000 && state.scores[0] !== state.scores[1],
    );
    const result = {
      pair,
      enabledTeam,
      rounds: state.round,
      moves,
      enabledScore: state.scores[enabledTeam],
      disabledScore: state.scores[1 - enabledTeam],
      margin: state.scores[enabledTeam] - state.scores[1 - enabledTeam],
      calls,
      roundDeckHashes,
      trajectoryHash: trajectory.digest('hex'),
    };
    matches.push(result);
    status.completedMatches = matches.length;
    emit({ type: 'match', ...result });
    fsyncSync(journal);
    save();
    return result;
  };
  save();
  try {
    for (let pair = 0; pair < requestedPairs; pair++) {
      checkDeadline();
      assert.deepEqual(
        sourceHashes(),
        sources,
        'Sources changed during evaluation',
      );
      const mirrored = [play(pair, 0), play(pair, 1)];
      const commonRounds = Math.min(...mirrored.map((match) => match.rounds));
      assert.deepEqual(
        mirrored[0].roundDeckHashes.slice(0, commonRounds),
        mirrored[1].roundDeckHashes.slice(0, commonRounds),
      );
      const record = { pair, matches: mirrored };
      pairs.push(record);
      emit({
        type: 'pair',
        pair,
        margins: mirrored.map((match) => match.margin),
      });
      status.completedPairs = pairs.length;
      save();
      await yieldTurn();
    }
    status.status = 'complete';
  } catch (error) {
    status.status = 'incomplete';
    status.failures.push(String(error));
    emit({
      type: 'failure',
      error: String(error),
      completedPairs: pairs.length,
      completedMatches: matches.length,
    });
  } finally {
    const after = sourceHashes();
    status.sourceUnchanged = JSON.stringify(after) === JSON.stringify(sources);
    if (!status.sourceUnchanged) {
      status.status = 'invalid-source-change';
      status.failures.push(
        'Source hashes changed; retain raw results but do not interpret as the frozen policy.',
      );
    }
    status.finishedAt = new Date().toISOString();
    status.elapsedSeconds = (Date.now() - startedAt) / 1000;
    const report = {
      manifest,
      ...status,
      ...declarationSummary(matches, pairs),
      sourcesAfter: after,
    };
    emit({
      type: 'complete',
      status: status.status,
      completedPairs: pairs.length,
      completedMatches: matches.length,
    });
    fsyncSync(journal);
    closeSync(journal);
    atomic(resolve(out, 'report.json'), report);
    save();
  }
  return status.status === 'complete';
}

if (
  process.argv[1] &&
  resolve(process.argv[1]) === fileURLToPath(import.meta.url)
) {
  const [output, count = '256'] = process.argv.slice(2);
  if (!output)
    throw Error('Usage: verify-declarations.mjs new-output-dir [pairs 2..256]');
  if (!(await verifyDeclarations(output, Number(count)))) process.exitCode = 1;
}
