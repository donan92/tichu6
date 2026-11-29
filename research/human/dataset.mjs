// Human exports lack full public history and the current pile. These columns
// must stay disconnected in the candidate network, not treated as real zeros.
import { prepareDataset } from '../../scripts/training-dataset.mjs';
import { classify, beats } from '../../src/game.js';
import { features, optionsFor } from '../dmc/policy.mjs';
import { canonicalActionKey } from '../deep/actions.mjs';

export const DISABLED_COLUMNS = [
  ...Array.from({ length: 62 }, (_, i) => 126 + i),
  195,
];

export function humanExamples(data) {
  const { partitions, ignoredBots } = prepareDataset(data);
  const sixSeatRounds = new Set(
    data.sessions
      .filter(
        (s) =>
          new Set(
            s.events.filter((e) => e.source === 'human').map((e) => e.seat),
          ).size === 6,
      )
      .map((s) => s.id),
  );
  const stats = {
    trainRows: partitions.train.length,
    validationRows: partitions.validation.length,
    testRows: partitions.test.length,
    ignoredBots,
    sixSeatRounds: sixSeatRounds.size,
    excludedStages: 0,
    excludedOutOfTurn: 0,
    forcedChoices: 0,
    invalid: 0,
    addedHumanCandidates: 0,
    truncatedExamples: 0,
  };
  const examples = [];
  for (const record of partitions.train) {
    const { observation: o, seat, action } = record;
    if (o.phase !== 'play' || !['play', 'pass'].includes(action.type)) {
      stats.excludedStages++;
      continue;
    }
    if (o.turn !== seat) {
      stats.excludedOutOfTurn++;
      continue;
    }
    const visible = {
      ...o,
      hands: o.counts.map((count, i) =>
        i === seat ? o.ownHand : Array(count).fill(null),
      ),
      pile: [], // Its feature is disabled below and in the model's first layer.
    };
    const options = optionsFor(visible, seat);
    let chosen;
    if (action.type === 'pass')
      chosen = options.find((option) => option.play.kind === 'pass');
    else {
      const cards = action.ids.map((id) => o.ownHand.find((c) => c.id === id));
      const play = cards.every(Boolean)
        ? classify(cards, o.top, action.phoenixRank)
        : null;
      const mustWish =
        o.wish &&
        options.length &&
        options.every((option) =>
          option.cards.some((c) => !c.special && c.rank === o.wish),
        );
      if (
        play &&
        beats(play, o.top) &&
        (!mustWish || cards.some((c) => !c.special && c.rank === o.wish))
      ) {
        const observed = { cards, play };
        const key = canonicalActionKey(observed);
        chosen = options.find((option) => canonicalActionKey(option) === key);
        if (!chosen) {
          chosen = observed;
          options.push(chosen);
          stats.addedHumanCandidates++;
        }
      }
    }
    if (!chosen || o.counts[seat] !== o.ownHand.length) {
      stats.invalid++;
      continue;
    }
    if (options.length < 2) {
      stats.forcedChoices++;
      continue;
    }
    const rows = options.map((option) => {
      const row = features(visible, seat, option, []);
      if (row.length !== 221)
        throw Error('Feature layout changed; review disconnected columns');
      for (const column of DISABLED_COLUMNS) row[column] = 0;
      return row;
    });
    examples.push({
      rows,
      choice: options.indexOf(chosen),
      group: record.matchGroup,
      round: record.roundId,
      call: o.calls[seat],
      partnerCalls: [o.calls[(seat + 2) % 6], o.calls[(seat + 4) % 6]],
    });
    stats.truncatedExamples += Number(record.truncated);
  }
  return { schema: 1, disabledColumns: DISABLED_COLUMNS, examples, stats };
}
