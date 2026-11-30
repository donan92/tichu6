export interface Declaration {
  player: string;
  team: 0 | 1;
  value: 100 | 200;
  success: boolean;
}
export interface ScoreRound {
  cards: [number, number];
  triple: null | 0 | 1;
  declarations: Declaration[];
}
export interface ScoreBook {
  createdAt?: number;
  id: string;
  title: string;
  teams: [string, string];
  target: number;
  rounds: ScoreRound[];
}
export const SCORE_KEY = 'tichu6.offline-scores.v1';
export function validRound(round: ScoreRound): boolean {
  return (
    [null, 0, 1].includes(round.triple) &&
    round.cards.length === 2 &&
    round.cards.every(
      (n) => Number.isInteger(n) && n >= -25 && n <= 225 && n % 5 === 0,
    ) &&
    round.cards[0] + round.cards[1] === 200 &&
    round.declarations.length <= 6 &&
    round.declarations.filter((d) => d.success).length <= 1 &&
    round.declarations.every(
      (d) =>
        typeof d.player === 'string' &&
        d.player.trim().length > 0 &&
        d.player.length <= 20 &&
        [0, 1].includes(d.team) &&
        [100, 200].includes(d.value) &&
        typeof d.success === 'boolean' &&
        (round.triple === null || !d.success || d.team === round.triple),
    ) &&
    new Set(round.declarations.map((d) => d.player.trim().toLowerCase()))
      .size === round.declarations.length &&
    [0, 1].every(
      (team) => round.declarations.filter((d) => d.team === team).length <= 3,
    )
  );
}
export function roundScore(round: ScoreRound): [number, number] {
  const score: [number, number] =
    round.triple === null
      ? [...round.cards]
      : round.triple === 0
        ? [300, 0]
        : [0, 300];
  for (const d of round.declarations)
    score[d.team] += d.success ? d.value : -d.value;
  return score;
}
export function totals(book: ScoreBook): [number, number] {
  return book.rounds.reduce<[number, number]>(
    (sum, r) => {
      const s = roundScore(r);
      return [sum[0] + s[0], sum[1] + s[1]];
    },
    [0, 0],
  );
}
export const SCORE_RETENTION_MS = 7 * 24 * 60 * 60 * 1000;
export const SCORE_MAX_BOOKS = 30;
export function pruneBooks(books: ScoreBook[], now = Date.now()): ScoreBook[] {
  return books
    .map((b) => ({ ...b, createdAt: b.createdAt ?? now }))
    .filter((b) => b.createdAt <= now && now - b.createdAt < SCORE_RETENTION_MS)
    .sort((a, b) => a.createdAt - b.createdAt)
    .slice(-SCORE_MAX_BOOKS);
}
export function loadBooks(raw: string | null, now = Date.now()): ScoreBook[] {
  if (!raw) return [];
  const data: unknown = JSON.parse(raw);
  if (!Array.isArray(data) || data.length > 1000)
    throw Error('Invalid score books');
  for (const b of data as ScoreBook[]) {
    if (
      !b ||
      typeof b.id !== 'string' ||
      (b.createdAt !== undefined &&
        (!Number.isSafeInteger(b.createdAt) || b.createdAt < 0)) ||
      typeof b.title !== 'string' ||
      b.title.length > 40 ||
      !Array.isArray(b.teams) ||
      b.teams.length !== 2 ||
      b.teams.some(
        (t) => typeof t !== 'string' || !t.trim() || t.length > 20,
      ) ||
      !Number.isInteger(b.target) ||
      b.target < 100 ||
      b.target > 10000 ||
      !Array.isArray(b.rounds) ||
      b.rounds.length > 200 ||
      !b.rounds.every(validRound)
    )
      throw Error('Invalid score book');
  }
  return pruneBooks(data as ScoreBook[], now);
}
