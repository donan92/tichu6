import { beforeEach, afterEach, it, expect, vi } from 'vitest';
import { createPinia, setActivePinia, disposePinia } from 'pinia';
import { mount } from '@vue/test-utils';
import I18NextVue from 'i18next-vue';
import { i18next } from '../../src/localization';
import { newGame, startRound, view, deck } from '../../src/game.js';
import { useSessionStore } from '../../src/stores/session';
import { savePractice } from '../../src/practice-storage';
import GameView from '../../src/views/GameView.vue';
import GameControls from '../../src/components/GameControls.vue';
import TrickHistory from '../../src/components/TrickHistory.vue';
import TurnClock from '../../src/components/TurnClock.vue';
let pinia: ReturnType<typeof createPinia>;
const mounted: { unmount(): void }[] = [];
const global = () => ({
  plugins: [
    pinia,
    [I18NextVue, { i18next }] as [
      typeof I18NextVue,
      { i18next: typeof i18next },
    ],
  ],
});
beforeEach(async () => {
  pinia = createPinia();
  setActivePinia(pinia);
  localStorage.clear();
  await i18next.changeLanguage('en');
});
afterEach(() => {
  mounted.splice(0).forEach((w) => w.unmount());
  disposePinia(pinia);
  vi.useRealTimers();
});
it('identifies callers, failed individual calls, and each passed seat on the table', () => {
  const game = view(startRound(newGame()), 0);
  game.calls = [100, 200, 0, 0, 0, 0];
  game.passed = [1, 4];
  game.callResults = [{ seat: 0, call: 100, success: false, delta: -100 }];
  const w = mount(GameView, { props: { game }, global: global() });
  mounted.push(w);
  expect(w.get('.declarations').text()).toContain(game.names[0]);
  expect(w.get('.declarations').text()).toContain(game.names[1]);
  const players = w.findAll('.player');
  expect(players[1]!.find('.pass-badge').exists()).toBe(true);
  expect(players[4]!.find('.pass-badge').exists()).toBe(true);
  expect(players[0]!.find('.pass-badge').exists()).toBe(false);
  expect(w.get('.call-results').text()).toContain('-100');
  expect(w.get('.call-results').text()).toContain('Penalty');
});
it('keeps the exchange draft after someone calls and allows revision after personal confirmation', async () => {
  const game = view(startRound(newGame()), 0);
  game.phase = 'exchange';
  const session = useSessionStore();
  session.game = game;
  session.selected = game.hand.slice(0, 2).map((c) => c.id);
  const w = mount(GameControls, { props: { game }, global: global() });
  mounted.push(w);
  const chosen = [...session.selected];
  const called = { ...game, calls: [0, 0, 100, 0, 0, 0] };
  session.game = called;
  await w.setProps({ game: called });
  expect(session.selected).toEqual(chosen);
  expect(w.get('.exchange-draft').text()).toContain(game.names[2]);
  await w
    .findAll('button')
    .find((b) => b.text() === 'Reselect cards')!
    .trigger('click');
  expect(session.selected).toEqual([]);
  const confirmed = {
    ...called,
    exchangeReady: [true, false, false, false, false, false],
  };
  session.game = confirmed;
  await w.setProps({ game: confirmed });
  session.toggleCard(game.hand[0]!.id);
  session.toggleCard(game.hand[1]!.id);
  expect(session.selected).toHaveLength(2);
  await w.vm.$nextTick();
  expect(w.get('button.primary').attributes('disabled')).toBeUndefined();
});
it('hides even accidentally provided archived tricks until match end, then offers per-trick disclosure', async () => {
  const game = view(startRound(newGame()), 0);
  game.phase = 'play';
  game.log = [{ code: 'log.pass', params: { name: 'Current' } }];
  game.trickHistory = [
    {
      round: 1,
      trick: 1,
      entries: [{ code: 'log.pass', params: { name: 'ArchivedPlayer' } }],
    },
  ];
  const w = mount(TrickHistory, { props: { game }, global: global() });
  mounted.push(w);
  expect(w.text()).toContain('Current');
  expect(w.text()).not.toContain('ArchivedPlayer');
  await w.setProps({ game: { ...game, phase: 'roundEnd' } });
  expect(w.text()).not.toContain('ArchivedPlayer');
  await w.setProps({ game: { ...game, phase: 'matchEnd' } });
  expect(w.get('.match-history details summary').text()).toContain('Trick 1');
  expect(w.text()).toContain('ArchivedPlayer');
});
it('counts down and restores a persisted practice deadline without extending it', async () => {
  vi.useFakeTimers();
  vi.setSystemTime(1000);
  const state = startRound(newGame());
  state.phase = 'play';
  state.turn = 0;
  state.last = 5;
  const top = deck().find((c) => c.rank === 2)!;
  state.top = { kind: 'single', power: 2, bomb: 0, size: 1, cards: [top] };
  state.hands = Array.from({ length: 6 }, (_, i) =>
    deck()
      .filter((c) => !c.special && c.rank === i + 3)
      .slice(0, 2),
  );
  savePractice(state, 'Tester');
  const session = useSessionStore();
  session.restorePractice();
  await vi.dynamicImportSettled();
  expect(session.round?.deadline).toBe(31000);
  const w = mount(TurnClock, {
    props: { phase: 'play', deadline: 31000 },
    global: global(),
  });
  mounted.push(w);
  await vi.advanceTimersByTimeAsync(1000);
  expect(w.text()).toContain('29s');
  session.restorePractice();
  await vi.dynamicImportSettled();
  expect(session.round?.deadline).toBe(31000);
  await vi.advanceTimersByTimeAsync(29000);
  expect(session.round?.passed).toContain(0);
  expect(session.round?.turn).toBe(1);
});

it('shows reconnection grace before switching to the normal thirty-second countdown', async () => {
  vi.useFakeTimers();
  vi.setSystemTime(1000);
  const w = mount(TurnClock, {
    props: { phase: 'play', deadline: 211000, reconnectUntil: 181000 },
    global: global(),
  });
  mounted.push(w);
  expect(w.text()).toContain('Waiting for reconnection');
  expect(w.text()).toContain('180s');
  await vi.advanceTimersByTimeAsync(180000);
  expect(w.text()).toBe('30s remaining');
  await w.setProps({ reconnectUntil: null, deadline: 211000 });
  expect(w.text()).toBe('30s remaining');
});

it('keeps pass/play above cards and shows only play for a selected bomb', async () => {
  const session = useSessionStore();
  const game = view(startRound(newGame()), 0);
  game.phase = 'play';
  game.turn = 1;
  game.hand = [0, 1, 2, 3].map((suit) => ({
    id: 'bomb' + suit,
    rank: 8,
    suit,
  }));
  game.played[0] = true;
  session.game = game;
  const w = mount(GameView, { props: { game }, global: global() });
  mounted.push(w);
  expect(w.find('.hand-heading').exists()).toBe(false);
  expect(w.find('.hand-play-row button').exists()).toBe(false);
  await w.setProps({ game: { ...game, turn: 0 } });
  expect(w.findAll('.hand-play-row button')).toHaveLength(1);
  expect(w.find('.hand-pass').exists()).toBe(true);
  session.selected = ['bomb0'];
  await w.vm.$nextTick();
  expect(w.findAll('.hand-play-row button')).toHaveLength(2);
  expect(
    w
      .get('.hand-panel')
      .element.firstElementChild?.classList.contains('hand-controls'),
  ).toBe(true);
  session.selected = game.hand.map((card) => card.id);
  await w.vm.$nextTick();
  expect(w.find('.hand-pass').exists()).toBe(false);
  expect(w.findAll('.hand-play-row button')).toHaveLength(1);
  await w.setProps({ game: { ...game, turn: 1 } });
  expect(w.findAll('.hand-play-row button')).toHaveLength(1);
  session.selected = [];
  await w.vm.$nextTick();
  expect(w.find('.hand-play-row button').exists()).toBe(false);
});

it('places Small Tichu below the hand in exchange and play, hiding it after a first play', async () => {
  const session = useSessionStore();
  const game = view(startRound(newGame()), 0);
  game.phase = 'exchange';
  session.game = game;
  const w = mount(GameView, { props: { game }, global: global() });
  mounted.push(w);
  await w.vm.$nextTick();
  expect(w.find('.hand-controls .small-call').exists()).toBe(false);
  expect(w.find('.hand-secondary-actions .small-call').exists()).toBe(true);
  const panel = w.get('.hand-panel').element;
  expect(
    panel.lastElementChild?.classList.contains('hand-secondary-actions'),
  ).toBe(true);
  await w.setProps({ game: { ...game, phase: 'play', turn: 0 } });
  expect(w.find('.hand-secondary-actions .small-call').exists()).toBe(true);
  expect(w.find('.hand-controls .hand-pass').exists()).toBe(true);
  await w.setProps({
    game: {
      ...game,
      phase: 'play',
      played: [true, false, false, false, false, false],
    },
  });
  expect(w.find('.small-call').exists()).toBe(false);
});

it('places the remaining-time bar immediately above the turn message', () => {
  const session = useSessionStore();
  const game = view(startRound(newGame()), 0);
  game.phase = 'play';
  game.deadline = Date.now() + 60000;
  game.deadlineDuration = 60000;
  session.game = game;
  const w = mount(GameView, { props: { game }, global: global() });
  mounted.push(w);
  const clock = w.get('.hand-controls > .turn-clock').element;
  expect(clock.nextElementSibling?.classList.contains('action-message')).toBe(
    true,
  );
  expect(w.find('.game > .turn-clock').exists()).toBe(false);
});

it('keeps practice selection after pass and collection and removes only played cards', async () => {
  vi.useFakeTimers();
  const state = startRound(newGame());
  state.phase = 'play';
  state.turn = 0;
  state.last = 0;
  const cards = deck().filter((c) => !c.special);
  const top = cards.find((c) => c.rank === 2)!;
  state.top = { kind: 'single', power: 2, size: 1, bomb: 0, cards: [top] };
  state.pile = [top];
  state.hands = Array.from({ length: 6 }, (_, i) =>
    cards.filter((c) => c.rank === i + 3).slice(0, 2),
  );
  state.passed = [1, 2, 3, 4, 5];
  savePractice(state, 'Tester');
  const session = useSessionStore();
  session.restorePractice();
  await vi.dynamicImportSettled();
  const ids = session.game!.hand.map((c) => c.id);
  session.selected = [...ids];
  session.submit({ type: 'pass' });
  expect(session.round?.phase).toBe('trick');
  expect(session.selected).toEqual(ids);
  session.submit({ type: 'collect' });
  expect(session.round?.phase).toBe('play');
  expect(session.selected).toEqual(ids);
  session.submit({ type: 'play', ids: [ids[0]!] });
  expect(session.selected).toEqual([ids[1]]);
});
