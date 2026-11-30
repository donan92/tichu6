<script setup lang="ts">
import { useTranslation } from 'i18next-vue';
import { useSessionStore } from '../stores/session';
import NicknameInput from '../components/NicknameInput.vue';
import PlayingCard from '../components/PlayingCard.vue';
import GameRules from '../components/GameRules.vue';
import VersionNotes from '../components/VersionNotes.vue';
import type { Card } from '../types';
const { t } = useTranslation();
defineEmits<{ utilities: [] }>();
const session = useSessionStore();
const samples: Card[] = [
  { id: 'hero-a', rank: 14, suit: 0 },
  { id: 'hero-p', rank: 15, suit: -1, special: 'phoenix' },
  { id: 'hero-d', rank: 16, suit: -1, special: 'dragon' },
];
</script>
<template>
  <main class="landing">
    <section class="hero">
      <div>
        <h1>{{ t('home.headline') }}</h1>
        <p class="hero-copy">{{ t('home.description') }}</p>
      </div>
      <div class="hero-cards" aria-hidden="true">
        <PlayingCard v-for="card in samples" :key="card.id" :card="card" />
      </div>
    </section>
    <section class="entry">
      <div class="entry-title">
        <h2>{{ t('home.seat') }}</h2>
      </div>
      <form class="entry-form" @submit.prevent="session.enterHall()">
        <p v-if="session.pendingInvite">{{ t('private.linkHint') }}</p>
        <NicknameInput v-model="session.nickname" label="home.nickname" />
        <div class="entry-actions">
          <button class="primary" type="submit" :disabled="session.busy">
            {{
              t(session.busy ? 'connection.connecting' : 'home.enter')
            }}</button><button
            class="quiet"
            type="button"
            @click="session.startPractice"
          >
            {{ t('home.practice') }}
          </button>
        </div>
        <p class="muted">{{ t('home.capacity') }}</p>
      </form>
    </section>
    <section class="entry">
      <h2>{{ t('utilities.title') }}</h2>
      <p>{{ t('utilities.description') }}</p>
      <button class="primary" data-utilities-entry @click="$emit('utilities')">
        {{ t('utilities.calculator') }}
      </button>
    </section>
    <GameRules />
    <footer class="home-footer">
      <div class="footer-brand">6T · <VersionNotes /></div>
      <p>{{ t('app.footer') }}</p>
    </footer>
  </main>
</template>
