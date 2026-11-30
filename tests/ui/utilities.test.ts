import { beforeEach, expect, it } from 'vitest';
import { mount } from '@vue/test-utils';
import I18NextVue from 'i18next-vue';
import { i18next } from '../../src/localization';
import UtilitiesView from '../../src/views/UtilitiesView.vue';
import { SCORE_KEY } from '../../src/offline-score';
beforeEach(async () => {
  localStorage.clear();
  await i18next.changeLanguage('en');
});
const render = () =>
  mount(UtilitiesView, { global: { plugins: [[I18NextVue, { i18next }]] } });
it('creates, records, edits and restores a local scorebook without a session', async () => {
  const wrapper = render();
  await wrapper.get('button.primary').trigger('click');
  await wrapper.get('form').trigger('submit');
  expect(wrapper.text()).toContain('Record your first round');
  await wrapper.get('.utility-bottom button').trigger('click');
  const inputs = wrapper.findAll('input');
  await inputs[0]!.setValue('120');
  expect((inputs[1]!.element as HTMLInputElement).value).toBe('80');
  expect(inputs[1]!.attributes('readonly')).toBeDefined();
  await wrapper.get('form').trigger('submit');
  expect(wrapper.get('.utility-table').text()).toContain('+120');
  await wrapper.get('[aria-label="Edit round 1"]').trigger('click');
  await wrapper.findAll('input')[0]!.setValue('50');
  expect((wrapper.findAll('input')[1]!.element as HTMLInputElement).value).toBe(
    '150',
  );
  await wrapper.get('form').trigger('submit');
  expect(wrapper.get('.utility-score').text()).toContain('50');
  expect(JSON.parse(localStorage.getItem(SCORE_KEY)!)[0].rounds).toHaveLength(
    1,
  );
  wrapper.unmount();
  const restored = render();
  expect(restored.text()).toContain('50 : 150');
  restored.unmount();
});
it('does not abandon draft on back without confirmation', async () => {
  const wrapper = render();
  await wrapper.get('button.primary').trigger('click');
  await wrapper.get('[aria-label="Back"]').trigger('click');
  expect(wrapper.text()).toContain('Discard your unsaved changes?');
  expect(wrapper.find('form').exists()).toBe(true);
  await wrapper.get('.utility-confirm button').trigger('click');
  expect(wrapper.find('.utility-confirm').exists()).toBe(false);
  wrapper.unmount();
});

it('preserves unreadable records instead of overwriting them', async () => {
  localStorage.setItem(SCORE_KEY, '{broken');
  const wrapper = render();
  expect(wrapper.get('[role="alert"]').text()).toContain('Unable to save');
  await wrapper.get('button.primary').trigger('click');
  await wrapper.get('form').trigger('submit');
  expect(localStorage.getItem(SCORE_KEY)).toBe('{broken');
  expect(wrapper.find('form').exists()).toBe(true);
  wrapper.unmount();
});

it('requires explicit confirmation before deleting a saved game', async () => {
  const wrapper = render();
  await wrapper.get('button.primary').trigger('click');
  await wrapper.get('form').trigger('submit');
  await wrapper.get('[aria-label="Settings"]').trigger('click');
  const remove = wrapper
    .findAll('button')
    .find((b) => b.text() === 'Delete game')!;
  await remove.trigger('click');
  expect(JSON.parse(localStorage.getItem(SCORE_KEY)!)).toHaveLength(1);
  await wrapper.get('.utility-confirm button').trigger('click');
  expect(JSON.parse(localStorage.getItem(SCORE_KEY)!)).toHaveLength(1);
  await remove.trigger('click');
  await wrapper.findAll('.utility-confirm button')[1]!.trigger('click');
  expect(JSON.parse(localStorage.getItem(SCORE_KEY)!)).toEqual([]);
  wrapper.unmount();
});

it('rounds numeric input on completion and suggests unique John Doe names', async () => {
  const wrapper = render();
  await wrapper.get('button.primary').trigger('click');
  await wrapper.get('form').trigger('submit');
  await wrapper.get('.utility-bottom button').trigger('click');
  await wrapper.findAll('input')[0]!.setValue('121');
  expect(wrapper.findAll('input')[0]!.attributes('inputmode')).toBe('numeric');
  await wrapper.findAll('input')[0]!.trigger('blur');
  expect((wrapper.findAll('input')[0]!.element as HTMLInputElement).value).toBe(
    '120',
  );
  await wrapper.findAll('input')[0]!.setValue('-25');
  expect((wrapper.findAll('input')[1]!.element as HTMLInputElement).value).toBe(
    '225',
  );
  const add = wrapper
    .findAll('button')
    .find((b) => b.text() === i18next.t('utilities.addDeclaration'))!;
  await add.trigger('click');
  await add.trigger('click');
  expect(
    wrapper
      .findAll('.utility-declaration input')
      .map((i) => (i.element as HTMLInputElement).value),
  ).toEqual(['John Doe', 'John Doe 2']);
  wrapper.unmount();
});

it('keeps typing intact, rounds on blur/submit, clamps and supports minus without a keyboard key', async () => {
  const wrapper = render();
  await wrapper.get('button.primary').trigger('click');
  await wrapper.get('form').trigger('submit');
  await wrapper.get('.utility-bottom button').trigger('click');
  const left = wrapper.findAll('input')[0]!;
  const right = wrapper.findAll('input')[1]!;
  await left.setValue('17');
  expect((left.element as HTMLInputElement).value).toBe('17');
  await left.trigger('blur');
  expect((left.element as HTMLInputElement).value).toBe('15');
  expect((right.element as HTMLInputElement).value).toBe('185');
  await wrapper
    .get('[aria-label="Toggle positive or negative score"]')
    .trigger('click');
  expect((left.element as HTMLInputElement).value).toBe('-15');
  await left.setValue('999');
  await left.trigger('blur');
  expect((left.element as HTMLInputElement).value).toBe('225');
  await left.setValue('');
  await left.trigger('blur');
  expect(wrapper.get('button.primary').attributes('disabled')).toBeDefined();
  await left.setValue('18');
  await wrapper.get('form').trigger('submit');
  expect(wrapper.get('.utility-score').text()).toContain('20');
  wrapper.unmount();
});
