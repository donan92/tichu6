<script setup lang="ts">
import { useSessionStore } from '../stores/session';
import { useText } from '../composables/useText';
const session = useSessionStore();
const { t, message } = useText();
</script>
<template>
  <main
    class="practice-loading"
    :aria-busy="session.practiceStatus === 'loading'"
  >
    <section aria-labelledby="practice-loading-title">
      <h1 id="practice-loading-title">
        {{
          t(
            session.practiceStatus === 'failed'
              ? 'practice.loadFailed'
              : 'practice.loading',
          )
        }}
      </h1>
      <p role="status">
        {{
          t(
            session.practiceStatus === 'failed'
              ? 'practice.loadFailedDescription'
              : 'practice.loadingDescription',
          )
        }}
      </p>
      <p v-if="session.notice" role="alert">{{ message(session.notice) }}</p>
      <button
        v-if="session.practiceStatus === 'failed'"
        type="button"
        class="primary"
        @click="session.retryPractice()"
      >
        {{ t('practice.loadRetry') }}
      </button>
      <button type="button" @click="session.cancelPracticeLoading()">
        {{ t('practice.loadCancel') }}
      </button>
    </section>
  </main>
</template>
<style scoped>
.practice-loading {
  min-height: 100svh;
  display: grid;
  place-items: center;
  padding: 24px;
  box-sizing: border-box;
  text-align: center;
}
section {
  width: 100%;
  max-width: 400px;
}
h1 {
  font-size: 22px;
}
p {
  line-height: 1.6;
}
button {
  margin-top: 16px;
  min-height: 48px;
  width: 100%;
}
</style>
