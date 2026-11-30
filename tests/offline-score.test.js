import test from 'node:test';
import assert from 'node:assert/strict';
import {
  validRound,
  roundScore,
  loadBooks,
  totals,
  pruneBooks,
  SCORE_RETENTION_MS,
} from '../src/offline-score.ts';
const round = () => ({ cards: [120, 80], triple: null, declarations: [] });
test('offline scores preserve negative card totals and personal declaration penalties', () => {
  const r = {
    ...round(),
    cards: [-25, 225],
    declarations: [
      { player: 'A', team: 0, value: 100, success: false },
      { player: 'B', team: 1, value: 200, success: true },
    ],
  };
  assert.equal(validRound(r), true);
  assert.deepEqual(roundScore(r), [-125, 425]);
  r.triple = 1;
  assert.deepEqual(roundScore(r), [-100, 500]);
});
test('invalid totals, repeated callers and multiple winners cannot be recorded', () => {
  assert.equal(validRound({ ...round(), cards: [120, 90] }), false);
  assert.equal(validRound({ ...round(), cards: [121, 79] }), false);
  const a = { player: 'A', team: 0, value: 100, success: true };
  assert.equal(
    validRound({ ...round(), declarations: [a, { ...a, player: 'B' }] }),
    false,
  );
  assert.equal(
    validRound({
      ...round(),
      declarations: [a, { ...a, player: ' a ', success: false }],
    }),
    false,
  );
  assert.equal(validRound({ ...round(), triple: 1, declarations: [a] }), false);
});
test('saved records round-trip and editing earlier rounds recalculates totals', () => {
  const book = {
    createdAt: Date.now(),
    id: 'one',
    title: 'Friends',
    teams: ['A', 'B'],
    target: 1000,
    rounds: [round(), round()],
  };
  assert.deepEqual(loadBooks(JSON.stringify([book])), [book]);
  assert.deepEqual(totals(book), [240, 160]);
  book.rounds[0].cards = [50, 150];
  assert.deepEqual(totals(book), [170, 230]);
  assert.throws(() => loadBooks('{'));
  assert.throws(() =>
    loadBooks(
      JSON.stringify([{ ...book, rounds: [{ ...round(), cards: [0, 0] }] }]),
    ),
  );
});

test('scorebooks expire at seven days and retain only newest thirty', () => {
  const now = SCORE_RETENTION_MS * 2;
  const books = Array.from({ length: 32 }, (_, i) => ({
    id: String(i),
    createdAt: now - 100 + i,
    rounds: [],
  }));
  assert.deepEqual(
    pruneBooks(books, now).map((b) => b.id),
    books.slice(2).map((b) => b.id),
  );
  assert.equal(
    pruneBooks([{ ...books[0], createdAt: now - SCORE_RETENTION_MS }], now)
      .length,
    0,
  );
  assert.equal(
    pruneBooks([{ ...books[0], createdAt: now - SCORE_RETENTION_MS + 1 }], now)
      .length,
    1,
  );
  const legacy = pruneBooks([{ id: 'legacy', rounds: [] }], now);
  assert.equal(legacy[0].createdAt, now);
  assert.equal(pruneBooks(legacy, now + SCORE_RETENTION_MS).length, 0);
});
