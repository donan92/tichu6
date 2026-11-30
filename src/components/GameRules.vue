<script setup lang="ts">
import { ref, defineAsyncComponent } from 'vue';
const BeginnerGuide = defineAsyncComponent(() => import('./BeginnerGuide.vue'));
import GuidePanel from './GuidePanel.vue';
import { useTranslation } from 'i18next-vue';
const { t } = useTranslation();
const showGuide = ref(false);
</script>
<template>
  <GuidePanel :title="t('combinations.title')">
    <ul>
      <li
        v-for="kind in [
          'single',
          'pair',
          'triple',
          'fullhouse',
          'straight',
          'pairs',
          'bomb',
        ]"
        :key="kind"
      >
        {{ t(`combinations.${kind}`) }}
      </li>
    </ul>
    <p>{{ t('combinations.compare') }}</p>
  </GuidePanel>
  <GuidePanel :title="t('beginner.title')">
    <button class="primary" @click="showGuide = true">
      {{ t('beginner.title') }}
    </button>
  </GuidePanel>
  <BeginnerGuide v-if="showGuide" @close="showGuide = false" />
</template>
