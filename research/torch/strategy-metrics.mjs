// Public observations only. Counters are diagnostics, not reward shaping.
export function strategyMetrics() {
  return {
    decisions: 0,
    partnerControl: 0,
    overcalledPartner: 0,
    finishAvailable: 0,
    missedFinish: 0,
    plays: 0,
    playedCards: 0,
    bombs: 0,
    highKicker: 0,
    phoenixBelowAce: 0,
  };
}

export function recordStrategy(metrics, view, seat, options, index) {
  const option = options[index];
  if (!option) throw Error('Invalid diagnostic choice');
  const pass = option.play.kind === 'pass';
  const finish = !pass && option.cards.length === view.hands[seat].length;
  const canFinish = options.some(
    (o) => o.play.kind !== 'pass' && o.cards.length === view.hands[seat].length,
  );
  const partner = Boolean(
    view.top &&
    view.last !== seat &&
    view.last % 2 === seat % 2 &&
    options.some((o) => o.play.kind === 'pass'),
  );
  metrics.decisions++;
  metrics.partnerControl += Number(partner);
  metrics.overcalledPartner += Number(partner && !pass && !finish);
  metrics.finishAvailable += Number(canFinish);
  metrics.missedFinish += Number(canFinish && !finish);
  metrics.plays += Number(!pass);
  metrics.playedCards += option.cards.length;
  metrics.bombs += Number(Boolean(option.play.bomb));
  metrics.highKicker += Number(
    option.play.kind === 'fullhouse' &&
      option.cards.some(
        (c) => !c.special && c.rank >= 13 && c.rank !== option.play.power,
      ),
  );
  metrics.phoenixBelowAce += Number(
    option.play.kind === 'single' &&
      option.cards[0]?.special === 'phoenix' &&
      view.top?.power === 13 &&
      !finish,
  );
}
