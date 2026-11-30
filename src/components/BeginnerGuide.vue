<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue';
import { useTranslation } from 'i18next-vue';
import PlayingCard from './PlayingCard.vue';
import { guidePages } from '../beginner-guide';
import type { Card } from '../types';
const emit = defineEmits<{ close: [] }>();
const { t } = useTranslation();
const index = ref(0);
const contents = ref(false);
const dialog = ref<HTMLDialogElement>();
const heading = ref<HTMLElement>();
const page = computed(() => guidePages[index.value]!);
const specials = ['mahjong', 'dog', 'dragon', 'phoenix'] as const;
const cards = computed<Card[]>(() =>
  page.value.ranks.map((rank, i) => ({
    id: `guide-${index.value}-${i}`,
    rank: rank > 0 ? rank : rank === -1 ? 1 : 15,
    suit: rank > 0 ? i % 4 : -1,
    ...(rank < 0 ? { special: specials[-rank - 1]! } : {}),
  })),
);
async function move(next: number) {
  index.value = Math.max(0, Math.min(guidePages.length - 1, next));
  contents.value = false;
  await nextTick();
  heading.value?.focus();
}
const startX = ref(0);
const startY = ref(0);
function swipe(event: TouchEvent) {
  const touch = event.changedTouches[0];
  if (!touch || contents.value) return;
  const dx = touch.clientX - startX.value;
  if (
    Math.abs(dx) > 60 &&
    Math.abs(dx) > Math.abs(touch.clientY - startY.value) * 2
  )
    void move(index.value + (dx < 0 ? 1 : -1));
}
const previousFocus = document.activeElement as HTMLElement | null;
onMounted(() => {
  dialog.value?.showModal();
  heading.value?.focus();
});
onUnmounted(() => previousFocus?.focus());
</script>
<template>
  <Teleport to="body">
    <dialog
      ref="dialog"
      class="beginner-guide"
      :aria-label="t('beginner.title')"
      @cancel.prevent="emit('close')"
    >
      <header>
        <button :aria-label="t('beginner.close')" @click="emit('close')">
          ←
        </button>
        <strong>{{ t('beginner.title') }}</strong>
        <button :aria-expanded="contents" @click="contents = !contents">
          {{ t('beginner.contents') }}
        </button>
      </header>
      <nav v-if="contents" :aria-label="t('beginner.contents')">
        <button
          v-for="(entry, i) in guidePages"
          :key="entry.key"
          @click="move(i)"
        >
          {{ i + 1 }}. {{ t(`beginner.${entry.key}.title`) }}
        </button>
      </nav>
      <article
        v-else
        @touchstart.passive="
          startX = $event.touches[0]?.clientX ?? 0;
          startY = $event.touches[0]?.clientY ?? 0;
        "
        @touchend.passive="swipe"
      >
        <p class="muted">
          {{
            t('beginner.progress', {
              current: index + 1,
              total: guidePages.length,
            })
          }}
        </p>
        <h1 ref="heading" tabindex="-1">
          {{ t(`beginner.${page.key}.title`) }}
        </h1>
        <div v-if="page.key === 'team'" class="guide-teams" aria-hidden="true">
          <span v-for="i in 6" :key="i" :class="{ blue: i % 2 === 0 }">{{
            i % 2 ? 'A' : 'B'
          }}</span>
        </div>
        <div v-if="cards.length" class="guide-cards">
          <PlayingCard v-for="card in cards" :key="card.id" :card="card" />
        </div>
        <div v-if="page.key === 'bomb'" class="guide-cards">
          <PlayingCard
            v-for="rank in [3, 4, 5, 6, 7]"
            :key="rank"
            :card="{ id: `bomb-${rank}`, rank, suit: 1 }"
          />
        </div>
        <p>{{ t(`beginner.${page.key}.body`) }}</p>
      </article>
      <footer>
        <button :disabled="index === 0" @click="move(index - 1)">
          {{ t('beginner.previous') }}
        </button>
        <button
          v-if="index < guidePages.length - 1"
          class="primary"
          @click="move(index + 1)"
        >
          {{ t('beginner.next') }}
        </button>
        <button v-else class="primary" @click="emit('close')">
          {{ t('beginner.close') }}
        </button>
      </footer>
    </dialog>
  </Teleport>
</template>
<style scoped>
.beginner-guide {
  width: min(100%, 680px);
  height: 100dvh;
  max-height: 100dvh;
  max-width: 100%;
  margin: auto;
  padding: 20px;
  border: 0;
  color: var(--ink);
  font-weight: 400;
  text-align: start;
  background: var(--bg);
  overflow-y: auto;
}
.beginner-guide::backdrop {
  background: #081421e8;
}
header,
footer {
  display: flex;
  align-items: center;
  gap: 12px;
}
header strong {
  flex: 1;
}
button {
  min-height: 48px;
}
article {
  margin: 24px 0;
  padding: 20px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--panel);
  min-height: 60dvh;
}
h1 {
  font-size: clamp(1.4rem, 5vw, 1.8rem);
  line-height: 1.4;
  letter-spacing: normal;
  outline: none;
}
p {
  font-size: var(--text-body);
  line-height: var(--leading-body);
}
footer button {
  flex: 1;
}
nav {
  display: grid;
  gap: 8px;
  margin: 20px 0;
}
nav button {
  text-align: start;
}
.guide-cards {
  display: flex;
  justify-content: center;
  gap: 6px;
  margin: 32px 0;
}
.guide-cards :deep(.card) {
  flex: 0 1 76px;
  width: 76px;
  min-width: 0;
  height: auto;
  aspect-ratio: 5 / 7;
  --card-corner-size: clamp(12px, 4vw, 22px);
}
.guide-teams {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin: 32px 0;
}
.guide-teams span {
  padding: 16px;
  background: var(--lime);
  color: #122538;
  text-align: center;
  border-radius: 8px;
  font-weight: bold;
}
.guide-teams .blue {
  background: var(--coral);
}
</style>
