import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { createPinia, disposePinia, setActivePinia } from 'pinia';
import { flushPromises, mount } from '@vue/test-utils';
import I18NextVue from 'i18next-vue';
import { useSessionStore } from '../../src/stores/session';
import {
  loadPracticeRuntime,
  type PracticeRuntime,
} from '../../src/load-practice-runtime';
import * as runtime from '../../src/practice-runtime';
import { loadPractice, PRACTICE_KEY } from '../../src/practice-storage';
import { i18next } from '../../src/localization';
import PracticeLoading from '../../src/components/PracticeLoading.vue';

vi.mock('../../src/load-practice-runtime', () => ({
  loadPracticeRuntime: vi.fn(),
}));
let pinia: ReturnType<typeof createPinia>;
let resolve: (value: PracticeRuntime) => void;
let reject: (error: Error) => void;
const mounted: { unmount(): void }[] = [];
beforeEach(async () => {
  vi.useFakeTimers();
  localStorage.clear();
  pinia = createPinia();
  setActivePinia(pinia);
  vi.mocked(loadPracticeRuntime)
    .mockReset()
    .mockImplementation(
      () =>
        new Promise((yes, no) => {
          resolve = yes;
          reject = no;
        }),
    );
  await i18next.changeLanguage('en');
});
afterEach(() => {
  mounted.splice(0).forEach((wrapper) => wrapper.unmount());
  disposePinia(pinia);
  vi.useRealTimers();
});

it('does not load a model on store creation; blocks practice actions until it is ready', async () => {
  const session = useSessionStore();
  expect(loadPracticeRuntime).not.toHaveBeenCalled();
  session.startPractice();
  expect(session.practiceStatus).toBe('loading');
  expect(session.game?.paused).toBe(true);
  const saved = loadPractice();
  const hand = structuredClone(session.game?.hand);
  session.submit({ type: 'grand', call: true });
  await vi.advanceTimersByTimeAsync(5000);
  expect(loadPractice()).toEqual(saved);
  resolve(runtime);
  await flushPromises();
  expect(session.practiceStatus).toBe('ready');
  expect(session.game?.paused).toBe(false);
  expect(session.game?.hand).toEqual(hand);
  session.submit({ type: 'grand', call: false });
  await vi.advanceTimersByTimeAsync(5000);
  expect(session.game?.phase).toBe('exchange');
});

it('shows a failed load with working retry, retaining the exact saved deal and deadline', async () => {
  const session = useSessionStore();
  session.startPractice();
  const saved = loadPractice();
  const wrapper = mount(PracticeLoading, {
    global: { plugins: [pinia, [I18NextVue, { i18next }]] },
  });
  mounted.push(wrapper);
  expect(wrapper.attributes('aria-busy')).toBe('true');
  reject(new Error('offline'));
  await flushPromises();
  expect(session.practiceStatus).toBe('failed');
  expect(wrapper.text()).toContain('could not load');
  expect(wrapper.attributes('aria-busy')).toBe('false');
  await wrapper.get('button.primary').trigger('click');
  expect(session.practiceStatus).toBe('loading');
  expect(wrapper.find('button.primary').exists()).toBe(false);
  resolve(runtime);
  await flushPromises();
  expect(session.practiceStatus).toBe('ready');
  expect(loadPractice()).toEqual(saved);
});

it('times out and rejects late completion from an older attempt after retry', async () => {
  const session = useSessionStore();
  session.startPractice();
  const oldResolve = resolve;
  await vi.advanceTimersByTimeAsync(15_000);
  expect(session.practiceStatus).toBe('failed');
  session.retryPractice();
  oldResolve(runtime);
  await flushPromises();
  expect(session.practiceStatus).toBe('loading');
  resolve(runtime);
  await flushPromises();
  expect(session.practiceStatus).toBe('ready');
});

it('cancel preserves the save and a late import cannot restart the game', async () => {
  const session = useSessionStore();
  session.startPractice();
  const saved = loadPractice();
  const wrapper = mount(PracticeLoading, {
    global: { plugins: [pinia, [I18NextVue, { i18next }]] },
  });
  mounted.push(wrapper);
  await wrapper.get('button').trigger('click');
  resolve(runtime);
  await flushPromises();
  await vi.advanceTimersByTimeAsync(10_000);
  expect(session.mode).toBe('home');
  expect(session.game).toBeNull();
  expect(loadPractice()).toEqual({ ...saved, suspended: true });
  expect(session.restorePractice()).toBe(false);
  session.startPractice();
  resolve(runtime);
  await flushPromises();
  expect(session.practiceStatus).toBe('ready');
  expect(loadPractice()).toEqual(saved);
});

it('cancelled loading stays suspended across store recreation and manual entry resumes the same game', async () => {
  let session = useSessionStore();
  session.startPractice();
  const saved = loadPractice();
  session.cancelPracticeLoading();
  disposePinia(pinia);
  pinia = createPinia();
  setActivePinia(pinia);
  session = useSessionStore();
  vi.mocked(loadPracticeRuntime).mockClear();
  expect(session.restorePractice()).toBe(false);
  expect(session.mode).toBe('home');
  expect(loadPracticeRuntime).not.toHaveBeenCalled();
  session.startPractice();
  resolve(runtime);
  await flushPromises();
  expect(loadPractice()).toEqual(saved);
  expect(session.practiceStatus).toBe('ready');
});

it('failed suspension keeps the saved game and shows a visible storage error', async () => {
  const session = useSessionStore();
  session.startPractice();
  const saved = localStorage.getItem(PRACTICE_KEY);
  const wrapper = mount(PracticeLoading, {
    global: { plugins: [pinia, [I18NextVue, { i18next }]] },
  });
  mounted.push(wrapper);
  const write = vi
    .spyOn(Storage.prototype, 'setItem')
    .mockImplementation(() => {
      throw new Error('storage unavailable');
    });
  try {
    session.cancelPracticeLoading();
    await flushPromises();
    expect(session.mode).toBe('demo');
    expect(session.practiceStatus).toBe('loading');
    expect(session.notice?.code).toBe('practice.saveFailed');
    expect(wrapper.get('[role="alert"]').text()).toContain('browser storage');
    expect(localStorage.getItem(PRACTICE_KEY)).toBe(saved);
  } finally {
    write.mockRestore();
  }
});

it('a disposed store and an earlier new-game load cannot overwrite a replacement', async () => {
  const session = useSessionStore();
  session.startPractice();
  const firstResolve = resolve;
  session.startPractice();
  const saved = loadPractice();
  firstResolve(runtime);
  await flushPromises();
  expect(session.practiceStatus).toBe('loading');
  expect(loadPractice()).toEqual(saved);
  disposePinia(pinia);
  resolve(runtime);
  await flushPromises();
  await vi.advanceTimersByTimeAsync(10_000);
  expect(loadPractice()).toEqual(saved);
});

it('uses one decision per scheduled bot turn and cancels it when the human changes state', async () => {
  const session = useSessionStore();
  session.startPractice();
  const action = vi.fn(runtime.botPolicy.action);
  resolve({
    ...runtime,
    botPolicy: { version: runtime.botPolicy.version, action },
  });
  await flushPromises();
  expect(action).toHaveBeenCalledTimes(1);
  session.submit({ type: 'grand', call: false });
  expect(action).toHaveBeenCalledTimes(2);
  await vi.advanceTimersByTimeAsync(800);
  // The next bot is scheduled, without a second inference for the previous bot.
  expect(action).toHaveBeenCalledTimes(3);
  expect(loadPractice()?.state.ready.filter(Boolean)).toHaveLength(2);
});
