import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import { createPinia, disposePinia, setActivePinia } from 'pinia';
import I18NextVue from 'i18next-vue';
import { nextTick } from 'vue';
import { i18next } from '../../src/localization';
import { useSessionStore } from '../../src/stores/session';
import { act, newGame, startRound, view } from '../../src/game.js';
import LeaveDialog from '../../src/components/LeaveDialog.vue';
import AppHeader from '../../src/components/AppHeader.vue';
import PlayingCard from '../../src/components/PlayingCard.vue';
import ExchangeReview from '../../src/components/ExchangeReview.vue';
import TurnClock from '../../src/components/TurnClock.vue';
import DeclarationNotice from '../../src/components/DeclarationNotice.vue';
import PassAction from '../../src/components/PassAction.vue';
import RoomView from '../../src/views/RoomView.vue';
import GameControls from '../../src/components/GameControls.vue';
import ScoreHistory from '../../src/components/ScoreHistory.vue';
import GameView from '../../src/views/GameView.vue';
import HandCards from '../../src/components/HandCards.vue';
import PrivateInvite from '../../src/components/PrivateInvite.vue';
import { VueDraggable } from 'vue-draggable-plus';
import HallView from '../../src/views/HallView.vue';
import NicknameInput from '../../src/components/NicknameInput.vue';
import type { RoundView } from '../../src/types';
let pinia: ReturnType<typeof createPinia>;
const wrappers: { unmount: () => void }[] = [];
const plugins = () => [
  pinia,
  [I18NextVue, { i18next }] as [typeof I18NextVue, { i18next: typeof i18next }],
];
beforeEach(async () => {
  Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
    configurable: true,
    value: function () {
      this.open = true;
    },
  });
  Object.defineProperty(HTMLDialogElement.prototype, 'close', {
    configurable: true,
    value: function () {
      this.open = false;
    },
  });
  localStorage.clear();
  pinia = createPinia();
  setActivePinia(pinia);
  await i18next.changeLanguage('en');
});
afterEach(() => {
  wrappers.splice(0).forEach((wrapper) => wrapper.unmount());
  disposePinia(pinia);
  vi.useRealTimers();
});
function round(): RoundView {
  return view(startRound(newGame()), 0);
}
describe('Vue interaction regressions', () => {
  it('preserves custom hand order across snapshots and resets without changing selected cards', async () => {
    const session = useSessionStore();
    const hand = [
      { id: 'a', rank: 2, suit: 0 },
      { id: 'b', rank: 3, suit: 0 },
      { id: 'c', rank: 4, suit: 0 },
    ];
    session.game = { ...round(), hand };
    session.selected = ['b'];
    const wrapper = mount(HandCards, {
      props: { hand, roundKey: 'room:1' },
      global: { plugins: plugins() },
    });
    wrappers.push(wrapper);
    const list = wrapper.findComponent(VueDraggable);
    list.vm.$emit('update:modelValue', [hand[2], hand[0], hand[1]]);
    await nextTick();
    const ids = () =>
      wrapper
        .findAllComponents(PlayingCard)
        .map((card) => card.props('card').id);
    expect(ids()).toEqual(['c', 'a', 'b']);
    await wrapper.setProps({ hand: structuredClone(hand) });
    expect(ids()).toEqual(['c', 'a', 'b']);
    expect(session.selected).toEqual(['b']);
    await wrapper
      .findAll('button')
      .find((b) => b.text() === i18next.t('play.resetSort'))!
      .trigger('click');
    expect(ids()).toEqual(['a', 'b', 'c']);
    expect(session.selected).toEqual(['b']);
    await wrapper
      .findAll('.hand button')[2]
      .trigger('keydown', { key: 'ArrowLeft', altKey: true });
    expect(ids()).toEqual(['a', 'c', 'b']);
    await wrapper.setProps({
      hand: [hand[1], hand[2], { id: 'd', rank: 5, suit: 0 }],
    });
    expect(ids()).toEqual(['c', 'b', 'd']);
    await wrapper.setProps({ roundKey: 'room:2' });
    expect(ids()).toEqual(['b', 'c', 'd']);
  });
  it('does not select a card from the click immediately after dragging', async () => {
    const session = useSessionStore();
    const hand = round().hand;
    session.game = { ...round(), hand };
    const toggle = vi.spyOn(session, 'toggleCard');
    const wrapper = mount(HandCards, {
      props: { hand, roundKey: 'room:1' },
      global: { plugins: plugins() },
    });
    wrappers.push(wrapper);
    const list = wrapper.findComponent(VueDraggable);
    list.vm.$emit('start');
    await wrapper.find('.hand button').trigger('click');
    list.vm.$emit('end');
    await wrapper.find('.hand button').trigger('click');
    expect(toggle).not.toHaveBeenCalled();
  });

  it.each([
    ['rank', 0, 'play'],
    ['rank', 1, 'play'],
    ['straightFlush', 0, 'play'],
    ['straightFlush', 1, 'play'],
    ['rank', 0, 'trick'],
    ['rank', 1, 'trick'],
    ['straightFlush', 0, 'trick'],
    ['straightFlush', 1, 'trick'],
  ] as const)(
    'submits %s bombs immediately on turn %s in %s without confirmation',
    async (kind, turn, phase) => {
      const session = useSessionStore();
      const game = round();
      game.phase = phase;
      game.last = turn;
      game.turn = turn;
      game.top = {
        kind: 'single',
        power: 2,
        bomb: 0,
        size: 1,
        cards: [{ id: 'top', rank: 2, suit: 1 }],
      };
      game.hand =
        kind === 'rank'
          ? Array.from({ length: 4 }, (_, suit) => ({
              id: `bomb-${suit}`,
              rank: 8,
              suit,
            }))
          : Array.from({ length: 5 }, (_, i) => ({
              id: `bomb-${i}`,
              rank: i + 3,
              suit: 0,
            }));
      session.game = game;
      session.selected = game.hand.map((card) => card.id);
      const submit = vi.spyOn(session, 'submit').mockImplementation(() => {});
      const wrapper = mount(GameControls, {
        props: { game },
        global: { plugins: plugins() },
      });
      wrappers.push(wrapper);
      await wrapper.get('button.primary').trigger('click');
      expect(submit).toHaveBeenCalledExactlyOnceWith(
        expect.objectContaining({ type: 'play', ids: session.selected }),
      );
      expect(document.querySelector('.action-confirm')).toBeNull();
    },
  );

  it.each([100, 200] as const)(
    'confirms declaration %s after requesting its one-time allowance',
    async (call) => {
      const session = useSessionStore();
      const game = round();
      game.phase = call === 200 ? 'grand' : 'play';
      game.turn = 0;
      session.game = game;
      const submit = vi.spyOn(session, 'submit').mockImplementation(() => {});
      const wrapper = mount(GameControls, {
        props: { game },
        global: { plugins: plugins() },
      });
      wrappers.push(wrapper);
      const text = i18next.t(
        call === 200 ? 'play.grandYes' : 'play.tichuShort',
      );
      await wrapper
        .findAll('button')
        .find((b) => b.text() === text)!
        .trigger('click');
      expect(submit).toHaveBeenCalledExactlyOnceWith({
        type: 'prepareCall',
        call,
      });
      await wrapper.setProps({
        game: {
          ...game,
          callConfirmUsed: [true, false, false, false, false, false],
        },
      });
      expect(document.querySelector('.action-confirm')).not.toBeNull();
      expect(submit).toHaveBeenCalledTimes(1);
      document
        .querySelector('.action-confirm')!
        .dispatchEvent(new Event('cancel'));
      await nextTick();
      expect(submit).toHaveBeenCalledTimes(1);
      await wrapper
        .findAll('button')
        .find((b) => b.text() === text)!
        .trigger('click');
      (
        document.querySelector(
          '.action-confirm button.primary',
        ) as HTMLButtonElement
      ).click();
      await nextTick();
      expect(submit).toHaveBeenLastCalledWith(
        call === 200 ? { type: 'grand', call: true } : { type: 'tichu' },
      );
    },
  );
  it('keeps bot start available for older lobby snapshots without isHost', async () => {
    const session = useSessionStore();
    session.game = {
      ...round(),
      phase: 'lobby',
      names: ['Owner', '', '', '', '', ''],
      leader: 0,
      spectator: false,
    };
    session.connected = true;
    const submit = vi.spyOn(session, 'submit').mockImplementation(() => {});
    const wrapper = mount(RoomView, { global: { plugins: plugins() } });
    wrappers.push(wrapper);
    const start = wrapper
      .findAll('button')
      .find((b) => b.text() === i18next.t('room.startWithBots'))!;
    expect(start.exists()).toBe(true);
    await start.trigger('click');
    expect(submit).toHaveBeenCalledWith({ type: 'start' });
    session.game = { ...session.game, isHost: false };
    await nextTick();
    expect(wrapper.text()).not.toContain(i18next.t('room.startWithBots'));
  });
  it('shows waiting members and disables occupied manual seats', async () => {
    const session = useSessionStore();
    session.connected = true;
    session.game = {
      ...round(),
      phase: 'lobby',
      teamMode: 'manual',
      isHost: true,
      names: ['Seated', '', '', '', '', ''],
      assignedSeat: -1,
      waitingPlayers: [{ name: 'Waiting', own: true }],
      participantCount: 2,
    };
    const submit = vi.spyOn(session, 'submit').mockImplementation(() => {});
    const wrapper = mount(RoomView, { global: { plugins: plugins() } });
    wrappers.push(wrapper);
    expect(wrapper.text()).toContain('Waiting');
    const seats = wrapper
      .findAll('.roster-row button')
      .filter((b) => b.text() === i18next.t('room.takeSeat'));
    expect(seats[0].attributes('disabled')).toBeDefined();
    await seats[1].trigger('click');
    expect(submit).toHaveBeenCalledWith({ type: 'chooseSeat', target: 1 });
  });

  it('keeps room actions disabled while disconnected or awaiting a response', async () => {
    const session = useSessionStore();
    session.connected = true;
    session.game = {
      ...round(),
      phase: 'lobby',
      teamMode: 'manual',
      isHost: true,
      names: ['Owner', '', '', '', '', ''],
      assignedSeat: 0,
      participantCount: 1,
    };
    const wrapper = mount(RoomView, { global: { plugins: plugins() } });
    wrappers.push(wrapper);
    const enabledActions = () =>
      wrapper
        .findAll('.room-setup button:not([disabled])')
        .map((button) => button.text());
    const manualActions = enabledActions();
    expect(manualActions).toEqual(
      expect.arrayContaining(
        [
          'room.randomMode',
          'room.moveToWaiting',
          'room.takeSeat',
          'room.addBot',
        ].map((key) => i18next.t(key)),
      ),
    );
    session.pending = true;
    await nextTick();
    expect(enabledActions()).toEqual([]);
    session.pending = false;
    session.connected = false;
    await nextTick();
    expect(enabledActions()).toEqual([]);
    session.connected = true;
    await nextTick();
    expect(enabledActions()).toEqual(manualActions);

    session.game = { ...session.game, teamMode: 'random' };
    await nextTick();
    expect(enabledActions()).toContain(i18next.t('room.startWithBots'));
    session.pending = true;
    await nextTick();
    expect(enabledActions()).toEqual([]);
  });

  it('shows extension at ten seconds and red progress warning at five', async () => {
    vi.useFakeTimers();
    vi.setSystemTime(1000);
    const wrapper = mount(TurnClock, {
      props: {
        deadline: 31000,
        duration: 30000,
        phase: 'play',
        canExtend: true,
      },
      global: { plugins: plugins() },
    });
    wrappers.push(wrapper);
    expect(wrapper.find('button').exists()).toBe(false);
    await vi.advanceTimersByTimeAsync(20000);
    expect(wrapper.find('button').exists()).toBe(true);
    await wrapper.get('button').trigger('click');
    expect(wrapper.emitted('extend')).toHaveLength(1);
    await vi.advanceTimersByTimeAsync(5000);
    expect(wrapper.classes()).toContain('urgent');
    expect(wrapper.get('progress').attributes('value')).toBe('5000');
  });
  it('announces new declarations and closes each notice after five seconds', async () => {
    vi.useFakeTimers();
    const game = round();
    const wrapper = mount(DeclarationNotice, {
      props: { game },
      global: { plugins: plugins() },
    });
    wrappers.push(wrapper);
    expect(document.querySelector('.declaration-overlay')).toBeNull();
    await wrapper.setProps({ game: { ...game, calls: [100, 0, 0, 0, 0, 0] } });
    expect(
      document.querySelector('.declaration-overlay')?.textContent,
    ).toContain(game.names[0]);
    await vi.advanceTimersByTimeAsync(4999);
    expect(document.querySelector('.declaration-overlay')).not.toBeNull();
    await vi.advanceTimersByTimeAsync(1);
    expect(document.querySelector('.declaration-overlay')).toBeNull();
  });
  it('requires confirmation before passing with a legal combination', async () => {
    const session = useSessionStore();
    const game = round();
    game.phase = 'play';
    game.turn = 0;
    game.hand = [{ id: '0-0-8', rank: 8, suit: 0 }];
    game.top = { kind: 'single', power: 3, bomb: 0, size: 1, cards: [] };
    session.game = game;
    const submit = vi.spyOn(session, 'submit').mockImplementation(() => {});
    const wrapper = mount(PassAction, {
      props: { game },
      global: { plugins: plugins() },
    });
    wrappers.push(wrapper);
    await wrapper.get('button').trigger('click');
    expect(submit).not.toHaveBeenCalled();
    const initialDialog = document.querySelector('.action-confirm');
    await wrapper.setProps({ game: JSON.parse(JSON.stringify(game)) });
    expect(document.querySelector('.action-confirm')).toBe(initialDialog);
    await wrapper.setProps({
      game: {
        ...JSON.parse(JSON.stringify(game)),
        revision: game.revision + 1,
      },
    });
    expect(document.querySelector('.action-confirm')).toBe(initialDialog);
    session.pending = true;
    await nextTick();
    expect(document.querySelector('.action-confirm')).toBe(initialDialog);
    session.pending = false;
    await nextTick();
    (
      document.querySelector(
        '.action-confirm button.primary',
      ) as HTMLButtonElement
    ).click();
    await nextTick();
    expect(submit).toHaveBeenCalledWith({ type: 'pass' });
    await wrapper.setProps({ game: { ...game, turn: 1 } });
    expect(document.querySelector('.action-confirm')).toBeNull();
  });

  it('shows private exchange partners and team-colored ranked plays, then removes the receipt', async () => {
    const session = useSessionStore();
    const game = round();
    game.phase = 'play';
    game.last = 3;
    game.top = {
      kind: 'pair',
      power: 10,
      size: 2,
      bomb: 0,
      cards: [
        { id: 'x', rank: 10, suit: 0 },
        { id: 'y', rank: 10, suit: 1 },
      ],
    };
    game.exchangeReview = [
      {
        partner: 2,
        sent: { id: 'a', rank: 4, suit: 0 },
        received: { id: 'b', rank: 14, suit: 3 },
      },
    ];
    session.game = game;
    const wrapper = mount(GameView, {
      props: { game },
      global: { plugins: plugins() },
    });
    wrappers.push(wrapper);
    expect(wrapper.get('.played-by').classes()).toContain('played-team-b');
    expect(wrapper.get('.played-by').text()).toContain('Team B');
    expect(wrapper.get('.played-by').text()).toContain('10 pair');
    expect(wrapper.get('.exchange-review').text()).toContain(game.names[2]);
    expect(wrapper.get('.exchange-review').text()).toContain('Sent');
    expect(wrapper.get('.exchange-review').text()).toContain('Received');
    await wrapper.setProps({ game: { ...game, exchangeReview: [] } });
    expect(wrapper.find('.exchange-review').exists()).toBe(false);
    await wrapper.setProps({ game: { ...game, spectator: true } });
    expect(wrapper.find('.exchange-review').exists()).toBe(false);
  });
  it('warns before forfeiting and supports cancel, Escape, repeated opening and focus return', async () => {
    Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
      configurable: true,
      value: function () {
        this.open = true;
      },
    });
    Object.defineProperty(HTMLDialogElement.prototype, 'close', {
      configurable: true,
      value: function () {
        this.open = false;
      },
    });
    const session = useSessionStore();
    session.startPractice();
    const header = mount(AppHeader, {
      attachTo: document.body,
      global: { plugins: plugins() },
    });
    wrappers.push(header);
    const button = header.get('button.quiet');
    (button.element as HTMLButtonElement).focus();
    await button.trigger('click');
    expect(session.leaving).toBe(true);
    const open = () =>
      mount(LeaveDialog, {
        attachTo: document.body,
        global: { plugins: plugins() },
      });
    let dialog = open();
    expect(dialog.text()).toContain('Give up this game?');
    await dialog.get('button').trigger('click');
    expect(session.leaving).toBe(false);
    dialog.unmount();
    expect(document.activeElement).toBe(button.element);
    await button.trigger('click');
    dialog = open();
    await dialog.get('dialog').trigger('cancel');
    expect(session.leaving).toBe(false);
    dialog.unmount();
    await button.trigger('click');
    dialog = open();
    await dialog.findAll('button')[1].trigger('click');
    expect(session.mode).toBe('home');
    expect(session.game).toBeNull();
    dialog.unmount();
  });

  it('advances counterclockwise for every player viewpoint and spectators', async () => {
    const session = useSessionStore();
    let state = startRound(newGame());
    state.phase = 'play';
    state.turn = 0;
    state.hands = state.hands.map((_, index) => [
      { id: `low-${index}`, rank: 2 + index, suit: 0 },
      { id: `high-${index}`, rank: 10, suit: 1 },
    ]);
    const wrapper = mount(GameView, {
      props: { game: view(state, 0) },
      global: { plugins: plugins() },
    });
    wrappers.push(wrapper);
    // CSS positions run clockwise: bottom, lower left, upper left, top,
    // upper right, lower right. Increasing engine seats must run opposite.
    for (const viewpoint of [0, 1, 2, 3, 4, 5, -1]) {
      session.game = {
        ...view(state, Math.max(0, viewpoint)),
        seat: viewpoint,
      };
      const base = Math.max(0, viewpoint);
      for (let turn = 0; turn < 6; turn++) {
        await wrapper.setProps({
          game: { ...view(state, base), turn, spectator: viewpoint < 0 },
        });
        const expectedPosition = (base - turn + 6) % 6;
        expect(wrapper.get('.player.active').classes()).toContain(
          `pos-${expectedPosition}`,
        );
        expect(wrapper.get('.pos-0 b').text()).toContain(state.names[base]);
      }
    }
    session.game = view(state, 0);
    state = act(state, 0, {
      type: 'play',
      ids: ['low-0'],
      wish: null,
      target: 2,
      phoenixRank: null,
    });
    await wrapper.setProps({ game: view(state, 0) });
    expect(wrapper.get('.player.active').classes()).toContain('pos-5');
    state = act(state, 1, { type: 'pass' });
    await wrapper.setProps({ game: view(state, 0) });
    expect(wrapper.get('.player.active').classes()).toContain('pos-4');
  });

  it('renders special artwork with localized card labels and ordered selection', async () => {
    const wrapper = mount(PlayingCard, {
      props: {
        card: { id: 'dragon', rank: 16, suit: -1, special: 'dragon' },
        interactive: true,
        pick: 1,
      },
      global: { plugins: plugins() },
    });
    wrappers.push(wrapper);
    expect(wrapper.find('.special-dragon .special-art').exists()).toBe(true);
    expect(wrapper.attributes('aria-label')).toBe(i18next.t('card.dragon'));
    expect(wrapper.attributes('aria-pressed')).toBe('true');
    expect(wrapper.get('.pick').text()).toBe('2');
    await wrapper.trigger('click');
    expect(wrapper.emitted('select')).toEqual([['dragon']]);
    await i18next.changeLanguage('ko');
    await nextTick();
    expect(wrapper.attributes('aria-label')).toBe(i18next.t('card.dragon'));
  });
  it('keeps playing-card and exchange names consistent in English and Korean', async () => {
    const ace = { id: 'ace', rank: 14, suit: 3 };
    const dragon = {
      id: 'dragon',
      rank: 16,
      suit: -1,
      special: 'dragon',
    } as const;
    for (const [language, aceName, dragonName, positionedName] of [
      ['en', 'Hearts A', 'Dragon', 'Hearts A (card 1)'],
      ['ko', '하트 A', '용', '하트 A (1번째 카드)'],
    ]) {
      await i18next.changeLanguage(language);
      const card = mount(PlayingCard, {
        props: { card: ace, position: 0 },
        global: { plugins: plugins() },
      });
      const review = mount(ExchangeReview, {
        props: {
          entries: [{ partner: 2, sent: ace, received: dragon }],
          names: ['A', 'B', 'C'],
        },
        global: { plugins: plugins() },
      });
      wrappers.push(card, review);
      expect(card.attributes('aria-label')).toBe(positionedName);
      expect(review.text()).toContain(aceName);
      expect(review.text()).toContain(dragonName);
      await card.setProps({ card: dragon, position: -1 });
      expect(card.attributes('aria-label')).toBe(dragonName);
      await review.setProps({ entries: [{ partner: 2, sent: dragon }] });
      expect(review.text()).toContain(dragonName);
      expect(review.text()).toContain(i18next.t('exchange.waiting'));
    }
  });
  it('keeps special names accessible without printing them, and marks mahjong as one', async () => {
    await i18next.changeLanguage('ko');
    for (const special of ['dragon', 'phoenix', 'dog', 'mahjong'] as const) {
      const wrapper = mount(PlayingCard, {
        props: { card: { id: special, rank: 1, suit: -1, special } },
        global: { plugins: plugins() },
      });
      wrappers.push(wrapper);
      expect(wrapper.attributes('aria-label')).toBe(
        i18next.t(`card.${special}`),
      );
      expect(wrapper.text().replace(/\s/g, '')).toBe(
        special === 'mahjong' ? '1' : '',
      );
    }
  });
  it('uses standard suits and distinct illustrated court ranks', () => {
    for (const [suit, name] of [
      'spade',
      'club',
      'diamond',
      'heart',
    ].entries()) {
      const wrapper = mount(PlayingCard, {
        props: { card: { id: `suit-${suit}`, rank: 14, suit } },
        global: { plugins: plugins() },
      });
      wrappers.push(wrapper);
      expect(wrapper.get('.card-emblem use').attributes('href')).toContain(
        `#${name}`,
      );
      expect(wrapper.attributes('aria-label')).toContain(
        i18next.t(`card.suit.${suit}`),
      );
    }
    for (const rank of [11, 12, 13]) {
      const wrapper = mount(PlayingCard, {
        props: { card: { id: `court-${rank}`, rank, suit: 0 } },
        global: { plugins: plugins() },
      });
      wrappers.push(wrapper);
      expect(wrapper.find(`.court-art.court-${rank}`).exists()).toBe(true);
    }
  });
  it('maps all twelve courts to unique artwork without changing suit identity', () => {
    const positions = new Set<string>();
    for (let suit = 0; suit < 4; suit++) {
      for (const rank of [11, 12, 13]) {
        const wrapper = mount(PlayingCard, {
          props: { card: { id: `${suit}-${rank}`, rank, suit } },
          global: { plugins: plugins() },
        });
        wrappers.push(wrapper);
        const style = wrapper.get('.court-art').attributes('style') ?? '';
        positions.add(style);
        expect(wrapper.classes()).toContain(`suit-${suit}`);
        expect(wrapper.find('.card-bottom').exists()).toBe(false);
        const rows = [0, 1, 3, 2];
        const artwork = wrapper.get('.court-art').element as HTMLElement;
        const [sx, sy] = artwork.style.backgroundSize
          .split(' ')
          .map(parseFloat);
        const [px, py] = artwork.style.backgroundPosition
          .split(' ')
          .map(parseFloat);
        const width = 108600 / sx,
          height = 144800 / sy;
        const x = (px / 100) * (1086 - width),
          y = (py / 100) * (1448 - height);
        // Each trimmed portrait must stay inside its own atlas cell.
        expect(x).toBeGreaterThanOrEqual((rank - 11) * 362);
        expect(x + width).toBeLessThanOrEqual((rank - 10) * 362);
        expect(y).toBeGreaterThanOrEqual(rows[suit] * 350);
        expect(y + height).toBeLessThanOrEqual((rows[suit] + 1) * 350);
      }
    }
    expect(positions.size).toBe(12);
  });
  it('renders the rank-matched pip count with mirrored columns and readable indices', () => {
    for (let rank = 2; rank <= 14; rank++) {
      if (rank >= 11 && rank <= 13) continue;
      const wrapper = mount(PlayingCard, {
        props: { card: { id: `card-${rank}`, rank, suit: 0 } },
        global: { plugins: plugins() },
      });
      wrappers.push(wrapper);
      expect(wrapper.findAll('svg')).toHaveLength(1);
      expect(wrapper.get('.card-corner').text()).toBe(
        rank === 14 ? 'A' : String(rank),
      );
      expect(wrapper.findAll('svg use')).toHaveLength(rank === 14 ? 1 : rank);
      if (rank !== 14) {
        const pips = wrapper.findAll('.card-pips use');
        const points = pips.map((pip) => [
          Number(pip.attributes('x')) + 11,
          Number(pip.attributes('y')) + 11,
        ]);
        expect(new Set(points.map(String)).size).toBe(rank);
        for (const [x, y] of points) {
          expect(points).toContainEqual([100 - x, y]);
          expect(x - 11).toBeGreaterThan(0);
          expect(x + 11).toBeLessThan(100);
          expect(y - 11).toBeGreaterThan(30);
          expect(y + 11).toBeLessThan(140);
        }
      }
      expect(wrapper.find('.card-bottom').exists()).toBe(false);
    }
  });
  it('shows 100-person capacity and allows room creation until the twentieth room', async () => {
    const session = useSessionStore();
    session.mode = 'hall';
    session.connected = true;
    session.directory = { count: 100, rooms: [] };
    const wrapper = mount(HallView, { global: { plugins: plugins() } });
    wrappers.push(wrapper);
    expect(wrapper.get('.counter').text()).toContain('100 / 100');
    const makeRoom = (i: number) => ({
      id: String(i),
      title: { adjective: 'moon', noun: 'garden', number: '001' },
      phase: 'lobby' as const,
      round: 0,
      scores: [0, 0] as [number, number],
      players: 1,
      online: 1,
      spectators: 0,
      mine: false,
    });
    session.directory.rooms = Array.from({ length: 19 }, (_, i) => makeRoom(i));
    await nextTick();
    const button = wrapper.get('.hall-tools button.primary');
    expect(button.attributes('disabled')).toBeUndefined();
    session.directory = {
      ...session.directory,
      rooms: [...session.directory.rooms, makeRoom(19)],
    };
    await nextTick();
    expect(button.attributes('disabled')).toBeDefined();
    session.directory = {
      ...session.directory,
      rooms: session.directory.rooms.slice(0, 19),
    };
    await nextTick();
    expect(button.attributes('disabled')).toBeUndefined();
    expect(wrapper.get('.hall-tools button.primary').element).toBe(
      button.element,
    );
  });
  it('starts five-bot practice from the lounge even while disconnected', async () => {
    vi.useFakeTimers();
    const session = useSessionStore();
    session.mode = 'hall';
    session.nickname = 'BotTest';
    session.connected = false;
    const wrapper = mount(HallView, { global: { plugins: plugins() } });
    wrappers.push(wrapper);
    const button = wrapper.get('.practice-entry button');
    expect(button.attributes('disabled')).toBeUndefined();
    expect(button.text()).toBe(i18next.t('home.practice'));
    await button.trigger('click');
    expect(session.mode).toBe('demo');
    expect(session.round?.names).toEqual(
      expect.arrayContaining([
        'BotTest',
        'SkyBot',
        'StarBot',
        'RiverBot',
        'SunBot',
        'SeaBot',
      ]),
    );
    expect(session.round?.hand).toHaveLength(10);
    await vi.dynamicImportSettled();
    session.submit({ type: 'grand', call: false });
    await vi.advanceTimersByTimeAsync(4200);
    expect(session.round?.phase).toBe('exchange');
    expect(session.round?.hand).toHaveLength(18);
    expect(session.notice).toBeNull();
  });
  it('changes language through a modal, dismisses it and restores trigger focus repeatedly', async () => {
    const wrapper = mount(AppHeader, {
      global: { plugins: plugins() },
      attachTo: document.body,
    });
    wrappers.push(wrapper);
    const trigger = wrapper.get('.choice-trigger');
    const element = trigger.element as HTMLButtonElement;
    element.focus();
    await trigger.trigger('click');
    const dialog = document.querySelector(
      'dialog.choice-dialog',
    ) as HTMLDialogElement;
    expect(dialog.open).toBe(true);
    expect(dialog.querySelector('.choice-cancel')?.textContent).toBe('Cancel');
    const choices = dialog.querySelectorAll<HTMLButtonElement>(
      '.choice-options button',
    );
    const korean = [...choices].find((button) =>
      button.textContent?.includes('한국어'),
    )!;
    korean.click();
    await flushPromises();
    expect(dialog.open).toBe(false);
    expect(document.activeElement).toBe(element);
    expect(localStorage.getItem('tichu6-language')).toBe('ko');
    const session = useSessionStore();
    session.mode = 'hall';
    session.connected = true;
    await nextTick();
    expect(wrapper.get('.choice-trigger').element).toBe(element);
    await trigger.trigger('click');
    dialog.dispatchEvent(new Event('cancel', { cancelable: true }));
    await nextTick();
    expect(dialog.open).toBe(false);
    expect(document.activeElement).toBe(element);
    await trigger.trigger('click');
    dialog.querySelector<HTMLButtonElement>('.choice-cancel')!.click();
    await nextTick();
    expect(dialog.open).toBe(false);
    expect(localStorage.getItem('tichu6-language')).toBe('ko');
  });
  it('preserves nickname typing focus when other state updates', async () => {
    const wrapper = mount(NicknameInput, {
      props: { modelValue: 'Ab12', label: 'home.nickname' },
      global: { plugins: plugins() },
      attachTo: document.body,
    });
    wrappers.push(wrapper);
    const input = wrapper.get('input').element as HTMLInputElement;
    input.focus();
    input.setSelectionRange(2, 2);
    await i18next.changeLanguage('ko');
    await nextTick();
    expect(wrapper.get('input').element).toBe(input);
    expect(document.activeElement).toBe(input);
    expect(input.selectionStart).toBe(2);
  });
  it('renders malicious names and translated history as text, never markup', () => {
    const game = round();
    game.names[0] = '<img src=x onerror=alert(1)>';
    game.log = [{ code: 'log.grand', params: { name: game.names[0] } }];
    const wrapper = mount(GameView, {
      props: { game },
      global: { plugins: plugins() },
    });
    wrappers.push(wrapper);
    expect(wrapper.findAll('img')).toHaveLength(0);
    expect(wrapper.text()).toContain(game.names[0]);
  });
  it('shows online room counts without untranslated placeholders', () => {
    const session = useSessionStore();
    session.directory = {
      count: 3,
      rooms: [
        {
          id: 'room',
          title: 'Table',
          phase: 'lobby',
          round: 0,
          scores: [0, 0],
          players: 2,
          online: 1,
          spectators: 1,
          mine: false,
        },
      ],
    };
    const wrapper = mount(HallView, { global: { plugins: plugins() } });
    wrappers.push(wrapper);
    expect(wrapper.text()).toContain('Online 1');
    expect(wrapper.text()).not.toContain('{{');
  });
  it('keeps cards and ordered exchange choices stable during server updates', async () => {
    const session = useSessionStore();
    const game = round();
    game.phase = 'exchange';
    game.exchangeReady = Array(6).fill(false);
    session.game = game;
    session.mode = 'room';
    const wrapper = mount(GameView, {
      props: { game },
      global: { plugins: plugins() },
    });
    wrappers.push(wrapper);
    const cards = wrapper.findAll('.hand button');
    const first = cards[0].element;
    await cards[1].trigger('click');
    await cards[0].trigger('click');
    expect(session.selected).toEqual([game.hand[1].id, game.hand[0].id]);
    await wrapper.setProps({ game: { ...game, revision: game.revision + 1 } });
    expect(wrapper.findAll('.hand button')[0].element).toBe(first);
    expect(wrapper.findAll('.hand button')[0].attributes('aria-pressed')).toBe(
      'true',
    );
  });
  it.each(['dog', 'mahjong', 'dragon'] as const)(
    'opens %s choices only after the action button and submits only after confirmation',
    async (special) => {
      const session = useSessionStore();
      const game = round();
      game.phase = special === 'dragon' ? 'trick' : 'play';
      game.turn = 0;
      game.last = 0;
      game.hand = [
        {
          id: special,
          rank: special === 'dog' ? 0 : special === 'mahjong' ? 1 : 16,
          suit: -1,
          special,
        },
      ];
      if (special === 'dragon')
        game.top = {
          kind: 'single',
          power: 16,
          size: 1,
          bomb: 0,
          cards: game.hand,
        };
      session.game = game;
      session.selected = [special];
      const submit = vi.spyOn(session, 'submit').mockImplementation(() => {});
      const wrapper = mount(GameControls, {
        props: { game },
        attachTo: document.body,
        global: { plugins: plugins() },
      });
      wrappers.push(wrapper);
      expect(wrapper.find('.choice-trigger').exists()).toBe(false);
      expect(document.querySelector('.action-confirm')).toBeNull();
      await wrapper.get('button.primary').trigger('click');
      if (special === 'dog') {
        expect(submit).toHaveBeenCalledWith({ type: 'prepareDog' });
        await wrapper.setProps({
          game: {
            ...game,
            dogPending: 0,
            deadline: Date.now() + 30000,
            deadlineDuration: 30000,
          },
        });
        submit.mockClear();
      }
      const confirm = () =>
        document.querySelector<HTMLButtonElement>(
          '.action-confirm button.primary',
        )!;
      expect(confirm().disabled).toBe(true);
      const choices = document.querySelectorAll<HTMLButtonElement>(
        '.special-choices button',
      );
      expect(choices.length).toBe(
        special === 'dog' ? 2 : special === 'mahjong' ? 14 : 3,
      );
      choices[1]!.click();
      await nextTick();
      expect(submit).not.toHaveBeenCalled();
      expect(confirm().disabled).toBe(false);
      const beforeRefresh = document.querySelector('.action-confirm');
      await wrapper.setProps({
        game: JSON.parse(JSON.stringify(wrapper.props('game'))),
      });
      expect(document.querySelector('.action-confirm')).toBe(beforeRefresh);
      expect(confirm().disabled).toBe(false);
      document
        .querySelector('.action-confirm')!
        .dispatchEvent(new Event('cancel'));
      await nextTick();
      if (special === 'dog') {
        expect(submit).toHaveBeenCalledWith({ type: 'cancelDog' });
        submit.mockClear();
      } else expect(submit).not.toHaveBeenCalled();
      expect(document.activeElement).toBe(
        wrapper.get('button.primary').element,
      );
      await wrapper.get('button.primary').trigger('click');
      expect(confirm().disabled).toBe(true);
      document
        .querySelectorAll<HTMLButtonElement>('.special-choices button')[1]!
        .click();
      await nextTick();
      confirm().click();
      await nextTick();
      expect(submit).toHaveBeenCalledExactlyOnceWith(
        expect.objectContaining(
          special === 'dragon'
            ? { type: 'collect', target: 3 }
            : special === 'dog'
              ? { type: 'play', target: 4 }
              : { type: 'play', wish: 2 },
        ),
      );
      await wrapper.get('button.primary').trigger('click');
      await wrapper.setProps({
        game: { ...game, turn: 1, revision: game.revision + 1 },
      });
      expect(document.querySelector('.action-confirm')).toBeNull();
    },
  );
  it('announces a required wished bomb only on the player turn and never submits it automatically', async () => {
    const session = useSessionStore();
    const game = round();
    game.phase = 'play';
    game.turn = 0;
    game.wish = 8;
    session.game = game;
    game.hand = Array.from({ length: 4 }, (_, suit) => ({
      id: `0-${suit}-8`,
      suit,
      rank: 8,
    }));
    game.top = { kind: 'bomb', bomb: 1, power: 3, size: 4, cards: [] };
    const submit = vi.spyOn(session, 'submit').mockImplementation(() => {});
    const wrapper = mount(GameControls, {
      props: { game },
      global: { plugins: plugins() },
    });
    wrappers.push(wrapper);
    expect(wrapper.get('[role="status"]').text()).toContain('8');
    expect(submit).not.toHaveBeenCalled();
    await wrapper.setProps({ game: { ...game, turn: 1 } });
    expect(wrapper.find('[role="status"]').exists()).toBe(false);
    await wrapper.setProps({
      game: { ...game, top: { ...game.top!, power: 9 } },
    });
    expect(wrapper.find('[role="status"]').exists()).toBe(false);
  });
  it('shows dealt spectator hands as static cards across deal and finish updates', async () => {
    const game = round();
    game.spectator = true;
    game.seat = -1;
    game.hand = [];
    const hands = Array.from({ length: 6 }, (_, seat) =>
      Array.from({ length: 18 }, (_, index) => ({
        id: `spectator-${seat}-${index}`,
        rank: 2 + (index % 13),
        suit: (seat + Math.floor(index / 13)) % 4,
      })),
    );
    game.spectatorHands = hands.map((hand) => hand.slice(0, 10));
    const wrapper = mount(GameView, {
      props: { game },
      global: { plugins: plugins() },
    });
    wrappers.push(wrapper);
    const panels = () => wrapper.findAll('.spectator-hands .hand-panel');
    expect(panels()).toHaveLength(6);
    expect(wrapper.findAll('.spectator-hands .card')).toHaveLength(60);
    expect(wrapper.findAll('.spectator-hands button')).toHaveLength(0);
    expect(wrapper.findComponent(HandCards).exists()).toBe(false);
    expect(wrapper.findComponent(GameControls).findAll('button')).toHaveLength(
      0,
    );
    panels().forEach((panel, seat) => {
      expect(panel.get('h3').text()).toContain(game.names[seat]);
      expect(panel.findAll('.card')).toHaveLength(10);
    });

    await wrapper.setProps({
      game: { ...game, phase: 'play', spectatorHands: hands },
    });
    expect(wrapper.findAll('.spectator-hands .card')).toHaveLength(108);
    await wrapper.setProps({
      game: {
        ...game,
        phase: 'play',
        spectatorHands: hands.map((hand, seat) => (seat === 2 ? [] : hand)),
      },
    });
    expect(panels()[2].text()).toContain(i18next.t('play.spectatorFinished'));
    expect(wrapper.findAll('.spectator-hands button')).toHaveLength(0);

    // Receiving the same fields must never render opponents' cards for a player.
    await wrapper.setProps({
      game: { ...game, spectator: false, seat: 0, hand: hands[0] },
    });
    expect(wrapper.find('.spectator-hands').exists()).toBe(false);
    expect(wrapper.findComponent(HandCards).props('hand')).toEqual(hands[0]);
  });
  it('offers no action buttons or private cards to spectators', () => {
    const game = round();
    game.spectator = true;
    game.seat = -1;
    game.hand = [];
    const wrapper = mount(GameControls, {
      props: { game },
      global: { plugins: plugins() },
    });
    wrappers.push(wrapper);
    expect(wrapper.findAll('button')).toHaveLength(0);
    expect(wrapper.text()).toContain(i18next.t('room.spectating'));
  });
  it('runs practice through declaration and exchange without reactive clone errors', async () => {
    vi.useFakeTimers();
    const session = useSessionStore();
    session.startPractice();
    expect(session.round?.phase).toBe('grand');
    expect(session.round?.hand).toHaveLength(10);
    await vi.dynamicImportSettled();
    session.submit({ type: 'grand', call: false });
    await vi.advanceTimersByTimeAsync(4200);
    expect(session.round?.phase).toBe('exchange');
    expect(session.round?.hand).toHaveLength(18);
    session.submit({
      type: 'exchange',
      ids: session.round!.hand.slice(0, 2).map((card) => card.id),
    });
    await vi.advanceTimersByTimeAsync(4200);
    expect(session.round?.phase).toBe('play');
    expect(session.notice).toBeNull();
  });
  it('rejects invalid nicknames before opening a connection', async () => {
    const session = useSessionStore();
    session.nickname = 'bad name';
    await session.enterHall();
    expect(session.notice?.code).toBe('error.invalidNickname');
    expect(session.busy).toBe(false);
    expect(session.mode).toBe('home');
  });
});

it('highlights a new Dragon recipient once, including cloned snapshots, then clears it', async () => {
  vi.useFakeTimers();
  const game = round();
  const wrapper = mount(GameView, {
    props: { game },
    global: { plugins: plugins() },
  });
  wrappers.push(wrapper);
  expect(wrapper.find('.dragon-recipient').exists()).toBe(false);
  const received = {
    ...game,
    dragonTransfer: { round: game.round, trick: 1, recipient: 3 },
  };
  await wrapper.setProps({ game: received });
  expect(wrapper.get('.dragon-recipient').text()).toContain(game.names[3]);
  await vi.advanceTimersByTimeAsync(3000);
  await wrapper.setProps({ game: structuredClone(received) });
  await vi.advanceTimersByTimeAsync(2000);
  expect(wrapper.find('.dragon-recipient').exists()).toBe(false);
  await wrapper.setProps({
    game: {
      ...received,
      dragonTransfer: { round: game.round, trick: 2, recipient: 1 },
    },
  });
  expect(wrapper.get('.dragon-recipient').text()).toContain(game.names[1]);
  await wrapper.setProps({ game: { ...received, round: game.round + 1 } });
  expect(wrapper.find('.dragon-recipient').exists()).toBe(false);
  wrapper.unmount();
  vi.useRealTimers();
});
it('does not replay an old Dragon transfer when entering a game', () => {
  const game = round();
  game.dragonTransfer = { round: game.round, trick: 1, recipient: 3 };
  const wrapper = mount(GameView, {
    props: { game },
    global: { plugins: plugins() },
  });
  wrappers.push(wrapper);
  expect(wrapper.find('.dragon-recipient').exists()).toBe(false);
});

it('opens round score history, keeps it open on updates, closes and restores focus', async () => {
  const game = round();
  game.scoreHistory = [{ round: 1, delta: [-100, 200], scores: [-100, 200] }];
  const wrapper = mount(ScoreHistory, {
    props: { game },
    attachTo: document.body,
    global: { plugins: plugins() },
  });
  wrappers.push(wrapper);
  await wrapper.get('.score-trigger').trigger('click');
  const dialog = document.querySelector('.score-dialog') as HTMLDialogElement;
  expect(dialog.open).toBe(true);
  expect(dialog.textContent).toContain('-100');
  expect(dialog.textContent).toContain('+200');
  await wrapper.setProps({
    game: {
      ...game,
      scoreHistory: [
        ...game.scoreHistory,
        { round: 2, delta: [40, 60], scores: [-60, 260] },
      ],
    },
  });
  expect(dialog.open).toBe(true);
  expect(dialog.querySelectorAll('tbody tr')).toHaveLength(2);
  dialog.dispatchEvent(new Event('cancel', { cancelable: true }));
  await nextTick();
  expect(dialog.open).toBe(false);
  expect(document.activeElement).toBe(wrapper.get('.score-trigger').element);
  await wrapper.get('.score-trigger').trigger('click');
  (dialog.querySelector('.score-close') as HTMLButtonElement).click();
  await nextTick();
  expect(dialog.open).toBe(false);
});

it('blocks native hand text selection and context menu while retaining ordinary card taps', async () => {
  const session = useSessionStore();
  const select = vi.spyOn(session, 'toggleCard').mockImplementation(() => {});
  const wrapper = mount(HandCards, {
    props: {
      hand: [{ id: 'touch-card', rank: 2, suit: 0 }],
      roundKey: 'touch:1',
    },
    global: { plugins: plugins() },
  });
  wrappers.push(wrapper);
  const card = wrapper.get('.card');
  for (const type of ['selectstart', 'contextmenu']) {
    const event = new Event(type, { bubbles: true, cancelable: true });
    card.element.dispatchEvent(event);
    expect(event.defaultPrevented).toBe(true);
  }
  expect(card.attributes('title')).toBeUndefined();
  await card.trigger('click');
  expect(select).toHaveBeenCalledExactlyOnceWith('touch-card');
});

it('cancels server Dog selection before opening the Mahjong wish dialog', async () => {
  const session = useSessionStore();
  const game = round();
  game.phase = 'play';
  game.turn = 0;
  game.top = null;
  game.dogPending = 0;
  game.hand = [
    { id: 'dog', special: 'dog', rank: 0, suit: -1 },
    { id: 'mahjong', special: 'mahjong', rank: 1, suit: -1 },
  ];
  session.game = game;
  session.selected = ['dog'];
  const submit = vi.spyOn(session, 'submit').mockImplementation(() => {});
  const wrapper = mount(GameControls, {
    props: { game },
    attachTo: document.body,
    global: { plugins: plugins() },
  });
  wrappers.push(wrapper);
  await nextTick();
  document
    .querySelector<HTMLButtonElement>('.action-confirm button[autofocus]')!
    .click();
  await nextTick();
  expect(submit).toHaveBeenCalledWith({ type: 'cancelDog' });
  const cancelled = { ...game, dogPending: null, revision: game.revision + 1 };
  session.game = cancelled;
  await wrapper.setProps({ game: cancelled });
  session.selected = ['mahjong'];
  await nextTick();
  await wrapper.get('button.primary').trigger('click');
  expect(document.querySelector('.special-choices.ranks')).not.toBeNull();
  expect(submit).not.toHaveBeenCalledWith({ type: 'play', ids: ['dog'] });
});

it('shows Small Tichu only before first play and before either declaration', async () => {
  const session = useSessionStore();
  const game = round();
  game.phase = 'play';
  game.turn = 1;
  game.played[0] = false;
  game.calls[0] = 0;
  session.game = game;
  const wrapper = mount(GameControls, {
    props: { game },
    global: { plugins: plugins() },
  });
  wrappers.push(wrapper);
  expect(wrapper.find('button.small-call').exists()).toBe(true);
  await wrapper.setProps({
    game: { ...game, played: [true, ...game.played.slice(1)] },
  });
  expect(wrapper.find('button.small-call').exists()).toBe(false);
  for (const call of [100, 200]) {
    await wrapper.setProps({
      game: { ...game, calls: [call, ...game.calls.slice(1)] },
    });
    expect(wrapper.find('button.small-call').exists()).toBe(false);
  }
  await wrapper.setProps({ game: { ...game, phase: 'exchange' } });
  expect(wrapper.find('button.small-call').exists()).toBe(true);
  await wrapper.setProps({ game: { ...game, spectator: true } });
  expect(wrapper.find('button.small-call').exists()).toBe(false);
});

it('uses the same disclosure component outside and inside gameplay and preserves open state', async () => {
  const { default: GameRules } =
    await import('../../src/components/GameRules.vue');
  const { default: ScoringGuide } =
    await import('../../src/components/ScoringGuide.vue');
  const rules = mount(GameRules, {
    attachTo: document.body,
    global: { plugins: plugins() },
  });
  const score = mount(ScoringGuide, {
    attachTo: document.body,
    global: { plugins: plugins() },
  });
  wrappers.push(rules, score);
  const panels = [...rules.findAll('details'), ...score.findAll('details')];
  expect(panels).toHaveLength(3);
  for (const panel of panels) {
    expect(panel.classes()).toContain('guide-panel');
    expect(panel.find('.guide-content').exists()).toBe(true);
    expect((panel.element as HTMLDetailsElement).open).toBe(false);
  }
  const first = panels[0].element as HTMLDetailsElement;
  first.open = true;
  await i18next.changeLanguage('en');
  await nextTick();
  expect(rules.find('details').element).toBe(first);
  expect(first.open).toBe(true);
  expect(rules.find('summary').text()).toBe(i18next.t('combinations.title'));
  await i18next.changeLanguage('ko');
});

it('highlights a new Dog recipient once, including cloned snapshots, then clears it', async () => {
  vi.useFakeTimers();
  const game = round();
  const wrapper = mount(GameView, {
    props: { game },
    global: { plugins: plugins() },
  });
  wrappers.push(wrapper);
  expect(wrapper.find('.dragon-recipient').exists()).toBe(false);
  const received = {
    ...game,
    dogTransfer: { round: game.round, trick: 1, recipient: 3 },
  };
  await wrapper.setProps({ game: received });
  expect(wrapper.get('.dragon-recipient').text()).toContain(game.names[3]);
  await vi.advanceTimersByTimeAsync(3000);
  await wrapper.setProps({ game: structuredClone(received) });
  await vi.advanceTimersByTimeAsync(2000);
  expect(wrapper.find('.dragon-recipient').exists()).toBe(false);
  await wrapper.setProps({
    game: {
      ...received,
      dogTransfer: { round: game.round, trick: 2, recipient: 1 },
    },
  });
  expect(wrapper.get('.dragon-recipient').text()).toContain(game.names[1]);
  await wrapper.setProps({ game: { ...received, round: game.round + 1 } });
  expect(wrapper.find('.dragon-recipient').exists()).toBe(false);
  wrapper.unmount();
  vi.useRealTimers();
});

it('normalizes six-character invite input and restores focus when dismissed', async () => {
  const session = useSessionStore();
  session.connected = true;
  const join = vi.spyOn(session, 'joinCode').mockImplementation(() => {});
  const trigger = document.createElement('button');
  document.body.append(trigger);
  trigger.focus();
  const wrapper = mount(PrivateInvite, {
    props: { joining: true },
    global: { plugins: plugins() },
  });
  wrappers.push(wrapper);
  const input = document.querySelector('dialog input') as HTMLInputElement;
  input.value = 'ab12cd';
  input.dispatchEvent(new Event('input', { bubbles: true }));
  await nextTick();
  expect(input.value).toBe('AB12CD');
  document
    .querySelector('dialog form')!
    .dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
  await nextTick();
  expect(join).toHaveBeenCalledWith('AB12CD');
  wrapper.unmount();
  expect(document.activeElement).toBe(trigger);
  trigger.remove();
});

it('copies an invite link with a fragment rather than a query parameter', async () => {
  const writeText = vi.fn().mockResolvedValue(undefined);
  Object.defineProperty(navigator, 'clipboard', {
    configurable: true,
    value: { writeText },
  });
  const wrapper = mount(PrivateInvite, {
    props: { code: 'AB12CD' },
    global: { plugins: plugins() },
  });
  wrappers.push(wrapper);
  document
    .querySelector('dialog form')!
    .dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
  await flushPromises();
  const url = new URL(writeText.mock.calls[0][0]);
  expect(url.hash).toBe('#join=AB12CD');
  expect(url.search).toBe('');
  expect(document.querySelector('dialog')!.textContent).toContain('copied');
});

it('consumes invitation fragments without retaining the code in the address bar', () => {
  history.replaceState(null, '', '/#join=AB12CD');
  const session = useSessionStore();
  expect(session.pendingInvite).toBe('AB12CD');
  expect(location.hash).toBe('');
});

it('shows hand/captured counts separately and pass beside the name across snapshot and locale updates', async () => {
  const game = { ...round(), passed: [1], capturedCounts: [0, 3, 0, 0, 0, 0] };
  game.names[1] = 'WWWWWWWW';
  game.capturedPoints[1] = 0;
  const wrapper = mount(GameView, {
    props: { game },
    global: { plugins: plugins() },
  });
  wrappers.push(wrapper);
  const player = wrapper.findAll('.player')[1]!;
  expect(player.get('.player-identity .pass-badge').text()).toBe('Passed');
  expect(player.get('.player-identity b').attributes('title')).toBe('WWWWWWWW');
  expect(player.get('.player-hand-count strong').text()).toBe(
    String(game.counts[1]),
  );
  expect(player.get('.player-captured-count strong').text()).toBe('3');
  expect(player.get('.player-captured-count').attributes('title')).toContain(
    'not points',
  );
  await wrapper.setProps({
    game: { ...game, passed: [], capturedCounts: [0, 8, 0, 0, 0, 0] },
  });
  expect(player.find('.pass-badge').exists()).toBe(false);
  expect(player.get('.player-captured-count strong').text()).toBe('8');
  await i18next.changeLanguage('ko');
  await nextTick();
  expect(player.get('.player-hand-count').text()).toContain('손패');
  expect(player.get('.player-captured-count').text()).toContain('획득');
  await wrapper.setProps({ game: { ...game, capturedCounts: undefined } });
  expect(player.get('.player-captured-count strong').text()).toBe('—');
});

it('keeps Led below counts alongside a name-adjacent Pass and clears it between tricks', async () => {
  const game: RoundView = {
    ...round(),
    phase: 'play',
    turn: 2,
    last: 1,
    passed: [0],
    trickStarter: 0,
    top: {
      kind: 'single',
      power: 4,
      size: 1,
      bomb: 0,
      cards: [{ id: 'top', rank: 4, suit: 0 }],
    },
  };
  const wrapper = mount(GameView, {
    props: { game },
    global: { plugins: plugins() },
  });
  wrappers.push(wrapper);
  const first = wrapper.findAll('.player')[0]!;
  expect(first.get('.player-identity .pass-badge').text()).toBe('Passed');
  expect(first.get('.player-meta .trick-starter-badge').text()).toBe('Led');
  expect(wrapper.findAll('.trick-starter-badge')).toHaveLength(1);
  await i18next.changeLanguage('ko');
  await nextTick();
  expect(first.get('.trick-starter-badge').text()).toBe('선공');
  await wrapper.setProps({ game: { ...game, top: null, trickStarter: null } });
  expect(wrapper.find('.trick-starter-badge').exists()).toBe(false);
  await wrapper.setProps({ game: { ...game, trickStarter: 2 } });
  expect(
    wrapper.findAll('.player')[2]!.find('.trick-starter-badge').exists(),
  ).toBe(true);
  await wrapper.setProps({ game: { ...game, phase: 'roundEnd' } });
  expect(wrapper.find('.trick-starter-badge').exists()).toBe(false);
});

it('shows each player’s latest current-trick combination through passes and clears between tricks', async () => {
  const game: RoundView = {
    ...round(),
    phase: 'play',
    passed: [0],
    top: {
      kind: 'single',
      power: 14,
      size: 1,
      bomb: 0,
      cards: [{ id: 'ace', rank: 14, suit: 0 }],
    },
  };
  const play = (index: number, power: number) => ({
    code: 'log.play',
    params: {
      name: game.names[index],
      kind: 'single',
      power,
      size: 1,
      bomb: 0,
    },
  });
  game.log = [
    play(0, 3),
    play(1, 5),
    play(0, 14),
    { code: 'log.pass', params: { name: game.names[0] } },
  ];
  const wrapper = mount(GameView, {
    props: { game },
    global: { plugins: plugins() },
  });
  wrappers.push(wrapper);
  const players = wrapper.findAll('.player');
  expect(players[0]!.get('.player-last-play').text()).toBe('A single');
  expect(players[1]!.get('.player-last-play').text()).toBe('5 single');
  expect(players[0]!.find('.pass-badge').exists()).toBe(true);
  expect(players[2]!.find('.player-last-play').exists()).toBe(false);
  await i18next.changeLanguage('ko');
  expect(players[0]!.get('.player-last-play').text()).toBe('A 싱글');
  await wrapper.setProps({ game: { ...game, phase: 'trick' } });
  expect(wrapper.findAll('.player-last-play')).toHaveLength(2);
  await wrapper.setProps({ game: { ...game, top: null, log: [] } });
  expect(wrapper.find('.player-last-play').exists()).toBe(false);
  await wrapper.setProps({ game: { ...game, phase: 'grand' } });
  expect(wrapper.find('.player-last-play').exists()).toBe(false);
});
