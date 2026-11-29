// Read-only diagnostic games against frozen policies, with public tactical counters.
import net from 'node:net';
import readline from 'node:readline';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
const [socketPath, source] = process.argv.slice(2);
const { act, botAction, newGame, startRound, team, legalPlays } = await import(
  pathToFileURL(resolve(source, 'src/game.js'))
);
const { optionsFor, features } = await import(
  pathToFileURL(resolve(source, 'research/dmc/policy.mjs'))
);
const { deal, observation } = await import(
  pathToFileURL(resolve(source, 'research/day/experiment.mjs'))
);
const socket = net.createConnection(socketPath),
  pending = [];
readline
  .createInterface({ input: socket })
  .on('line', (line) => pending.shift()?.resolve(JSON.parse(line)));
for (const type of ['error', 'close'])
  socket.on(type, (error) => {
    for (const p of pending.splice(0))
      p.reject(Error(String(error ?? 'closed')));
  });
const rpc = (m) =>
  new Promise((resolve, reject) => {
    pending.push({ resolve, reject });
    socket.write(JSON.stringify(m) + '\n');
  });
const encode = (rows) =>
  Buffer.from(Float32Array.from(rows.flat()).buffer).toString('base64');
const empty = () => ({
  decisions: 0,
  passes: 0,
  finishAvailable: 0,
  missedFinish: 0,
  partnerControl: 0,
  overcalledPartner: 0,
  bombAvailable: 0,
  bombs: 0,
  bombSplit: 0,
  highKicker: 0,
  phoenixBelowAce: 0,
  playedCards: 0,
  plays: 0,
  qSquaredError: 0,
  qMean: 0,
  qSpread: 0,
});
async function play(t) {
  let s = startRound(newGame(), deal(t.namespace, t.seed)),
    moves = 0;
  const history = [],
    d = empty(),
    predictions = [];
  while (!['roundEnd', 'matchEnd'].includes(s.phase)) {
    if (++moves > 2000) throw Error('move bound');
    const seat =
      s.phase === 'grand'
        ? s.ready.findIndex((x) => !x)
        : s.phase === 'exchange'
          ? s.exchanges.findIndex((x) => !x)
          : s.phase === 'trick'
            ? s.last
            : s.turn;
    let action;
    if (s.phase === 'play' && team(seat) === t.team) {
      const v = observation(s, seat),
        options = optionsFor(v, seat),
        rows = options.map((o) => features(v, seat, o, history));
      const reply = await rpc({
        type: 'predict',
        model: t.model,
        rows: encode(rows),
      });
      if (!Number.isSafeInteger(reply.index) || !options[reply.index])
        throw Error('invalid action');
      const o = options[reply.index],
        pass = o.play.kind === 'pass',
        finish = o.cards.length === s.hands[seat].length;
      const canFinish = options.some(
        (x) => x.cards.length === s.hands[seat].length,
      );
      const partner =
        s.top &&
        team(s.last) === team(seat) &&
        options.some((x) => x.play.kind === 'pass');
      const bombs = legalPlays(v.hands[seat]).filter((x) => x.play.bomb);
      const used = new Set(o.cards.map((c) => c.id));
      d.decisions++;
      d.passes += Number(pass);
      d.finishAvailable += Number(canFinish);
      d.missedFinish += Number(canFinish && !finish);
      d.partnerControl += Number(Boolean(partner));
      d.overcalledPartner += Number(partner && !pass && !finish);
      d.bombAvailable += Number(options.some((x) => x.play.bomb));
      d.bombs += Number(Boolean(o.play.bomb));
      d.bombSplit += Number(
        !o.play.bomb &&
          bombs.some(
            (b) =>
              b.cards.some((c) => used.has(c.id)) &&
              b.cards.some((c) => !used.has(c.id)),
          ),
      );
      d.highKicker += Number(
        o.play.kind === 'fullhouse' &&
          o.cards.some(
            (c) => !c.special && c.rank >= 13 && c.rank !== o.play.power,
          ),
      );
      d.phoenixBelowAce += Number(
        o.play.kind === 'single' &&
          o.cards[0]?.special === 'phoenix' &&
          s.top?.power === 13 &&
          !finish,
      );
      d.plays += Number(!pass);
      d.playedCards += o.cards.length;
      d.qMean += reply.value;
      d.qSpread += reply.spread;
      predictions.push(reply.value);
      action = pass
        ? { type: 'pass' }
        : {
            type: 'play',
            ids: o.cards.map((c) => c.id),
            wish: o.cards.some((c) => c.special === 'mahjong') ? 14 : null,
            phoenixRank: o.play.phoenixRank ?? null,
            target:
              [(seat + 2) % 6, (seat + 4) % 6]
                .filter((i) => s.hands[i].length)
                .sort((a, b) => s.hands[a].length - s.hands[b].length)[0] ??
              (seat + 2) % 6,
          };
    } else action = botAction(s, seat);
    const before = s;
    s = act(s, seat, action);
    if (action.type !== 'exchange') {
      const e = { seat, type: action.type };
      if (action.type === 'play')
        e.cards = action.ids.map((id) => {
          const c = before.hands[seat].find((c) => c.id === id);
          return {
            rank: c.rank,
            suit: c.suit,
            ...(c.special ? { special: c.special } : {}),
          };
        });
      history.push(e);
      if (history.length > 128) history.shift();
    }
  }
  const margin = s.delta[t.team] - s.delta[1 - t.team];
  d.qSquaredError = predictions.reduce(
    (sum, q) => sum + (q - margin / 1000) ** 2,
    0,
  );
  return {
    type: 'result',
    id: t.id,
    model: t.model,
    seed: t.seed,
    team: t.team,
    margin,
    moves,
    firstOut: team(s.finish[0]) === t.team,
    d,
  };
}
try {
  for (;;) {
    const t = await rpc({ type: 'task' });
    if (t.stop) break;
    await rpc(await play(t));
  }
  socket.end();
} catch (e) {
  console.error(String(e));
  socket.destroy();
  process.exitCode = 1;
}
