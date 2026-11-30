import { expect, it, vi } from 'vitest';
import { mount } from '@vue/test-utils';
import I18NextVue from 'i18next-vue';
import { i18next } from '../../src/localization';
import BeginnerGuide from '../../src/components/BeginnerGuide.vue';
import { guidePages } from '../../src/beginner-guide';
it('navigates all eighteen illustrated lessons and contents, then closes', async () => {
  HTMLDialogElement.prototype.showModal = vi.fn();
  await i18next.changeLanguage('en');
  const wrapper = mount(BeginnerGuide, {
    global: { plugins: [[I18NextVue, { i18next }]], stubs: { teleport: true } },
  });
  for (let i = 0; i < guidePages.length; i++) {
    expect(wrapper.get('h1').text()).toBe(
      i18next.t(`beginner.${guidePages[i]!.key}.title`),
    );
    if (i < guidePages.length - 1)
      await wrapper.get('footer .primary').trigger('click');
  }
  await wrapper.get('header button[aria-expanded]').trigger('click');
  expect(wrapper.findAll('nav button')).toHaveLength(18);
  await wrapper.findAll('nav button')[5]!.trigger('click');
  expect(wrapper.get('h1').text()).toBe('Read ranks and suits');
  expect(wrapper.findAll('.guide-cards .card')).toHaveLength(4);
  await wrapper.get('header button').trigger('click');
  expect(wrapper.emitted('close')).toHaveLength(1);
  wrapper.unmount();
});
