<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue';
import { useTranslation } from 'i18next-vue';
import {
  SCORE_KEY,
  loadBooks,
  pruneBooks,
  roundScore,
  totals,
  validRound,
  type ScoreBook,
  type ScoreRound,
} from '../offline-score';
const { t } = useTranslation();
const emit = defineEmits<{ close: [] }>();
const books = ref<ScoreBook[]>([]);
const storageError = ref(false);
let unreadable = false;
try {
  books.value = loadBooks(localStorage.getItem(SCORE_KEY));
  if (localStorage.getItem(SCORE_KEY))
    localStorage.setItem(SCORE_KEY, JSON.stringify(books.value));
} catch {
  storageError.value = true;
  unreadable = true;
}
const screen = ref<'list' | 'setup' | 'board' | 'round'>('list');
const selected = ref<string | null>(null);
const book = computed(() => books.value.find((b) => b.id === selected.value));
const heading = ref<HTMLElement>();
onMounted(() => heading.value?.focus());
const title = ref('');
const teams = ref<[string, string]>(['', '']);
const target = ref(1000);
const editingSettings = ref(false);
const editingRound = ref<number | null>(null);
const draft = ref<ScoreRound>({
  cards: [100, 100],
  triple: null,
  declarations: [],
});
const confirmDiscard = ref(false);
const confirmDelete = ref(false);
const validSettings = computed(
  () =>
    title.value.trim().length > 0 &&
    teams.value.every((v) => v.trim()) &&
    Number.isInteger(target.value) &&
    target.value >= 100 &&
    target.value <= 10000,
);
const sum = computed(() => (book.value ? totals(book.value) : [0, 0]));
const preview = computed(() => roundScore(draft.value));
const signed = (n: number) => (n > 0 ? `+${n}` : String(n));
async function navigate(page: typeof screen.value) {
  screen.value = page;
  confirmDiscard.value = false;
  confirmDelete.value = false;
  await nextTick();
  heading.value?.focus();
}
function persist(next: ScoreBook[]) {
  if (unreadable) return false;
  try {
    next = pruneBooks(next);
    localStorage.setItem(SCORE_KEY, JSON.stringify(next));
    books.value = next;
    storageError.value = false;
    return true;
  } catch {
    storageError.value = true;
    return false;
  }
}
function roundedPoints(value: number) {
  return Math.max(-25, Math.min(225, Math.round(value / 5) * 5));
}
function cardPointsFor(value: number): ScoreRound['cards'] {
  return [value, 200 - value];
}
function normalizedRound(): ScoreRound {
  const value = roundedPoints(draft.value.cards[0]);
  return { ...draft.value, cards: cardPointsFor(value) };
}
const canSaveRound = computed(() => validRound(normalizedRound()));
function setCardPoints(event: Event) {
  const input = event.target as HTMLInputElement;
  const raw = input.value.replace(/(?!^)-|[^0-9-]/g, '');
  input.value = raw;
  const value = raw === '' || raw === '-' ? NaN : Number(raw);
  draft.value.cards = cardPointsFor(value);
}
function finishCardPoints() {
  if (Number.isFinite(draft.value.cards[0])) draft.value = normalizedRound();
}
function toggleSign() {
  if (!Number.isFinite(draft.value.cards[0])) return;
  const value = -draft.value.cards[0];
  draft.value.cards = cardPointsFor(value);
  finishCardPoints();
}
function defaultPlayer() {
  const names = new Set(
    draft.value.declarations.map((d) => d.player.toLowerCase()),
  );
  let name = 'John Doe';
  for (let i = 2; names.has(name.toLowerCase()); i++) name = `John Doe ${i}`;
  return name;
}
let expiryTimer: ReturnType<typeof setInterval> | undefined;
onMounted(() => {
  expiryTimer = setInterval(() => {
    const next = pruneBooks(books.value);
    if (
      next.length !== books.value.length &&
      persist(next) &&
      selected.value &&
      !book.value
    ) {
      selected.value = null;
      void navigate('list');
    }
  }, 30_000);
});
onUnmounted(() => clearInterval(expiryTimer));
function setup(edit = false) {
  editingSettings.value = edit;
  title.value =
    edit && book.value ? book.value.title : t('utilities.defaultTitle');
  teams.value =
    edit && book.value
      ? [...book.value.teams]
      : [t('utilities.teamA'), t('utilities.teamB')];
  target.value = edit && book.value ? book.value.target : 1000;
  void navigate('setup');
}
function saveSettings() {
  if (!validSettings.value) return;
  const entry: ScoreBook = {
    createdAt:
      editingSettings.value && book.value ? book.value.createdAt : Date.now(),
    id:
      editingSettings.value && book.value ? book.value.id : crypto.randomUUID(),
    title: title.value.trim(),
    teams: teams.value.map((v) => v.trim()) as [string, string],
    target: target.value,
    rounds: editingSettings.value && book.value ? book.value.rounds : [],
  };
  const next = editingSettings.value
    ? books.value.map((b) => (b.id === entry.id ? entry : b))
    : [...books.value, entry];
  if (!persist(next)) return;
  selected.value = entry.id;
  void navigate('board');
}
function openRound(index: number | null = null) {
  editingRound.value = index;
  draft.value =
    index === null
      ? { cards: [100, 100], triple: null, declarations: [] }
      : JSON.parse(JSON.stringify(book.value!.rounds[index]));
  void navigate('round');
}
function saveRound() {
  finishCardPoints();
  if (!book.value || !validRound(draft.value)) return;
  const updated = JSON.parse(JSON.stringify(book.value)) as ScoreBook;
  if (editingRound.value === null) updated.rounds.push(draft.value);
  else updated.rounds[editingRound.value] = draft.value;
  if (
    updated.rounds.length > 200 ||
    !persist(books.value.map((b) => (b.id === updated.id ? updated : b)))
  )
    return;
  void navigate('board');
}
function back() {
  if (screen.value === 'round' || screen.value === 'setup') {
    confirmDiscard.value = true;
    return;
  }
  if (screen.value === 'board') void navigate('list');
  else emit('close');
}
function discard() {
  void navigate(
    screen.value === 'round' || editingSettings.value ? 'board' : 'list',
  );
}
function removeBook() {
  if (persist(books.value.filter((b) => b.id !== selected.value)))
    void navigate('list');
}
</script>
<template>
  <main class="utilities">
    <header class="utility-nav">
      <button type="button" :aria-label="t('utilities.back')" @click="back">
        ←
      </button>
      <h1 ref="heading" tabindex="-1">
        {{
          t(
            screen === 'list'
              ? 'utilities.title'
              : screen === 'setup'
                ? 'utilities.settings'
                : screen === 'round'
                  ? 'utilities.roundTitle'
                  : 'utilities.calculator',
            {
              count:
                editingRound === null
                  ? (book?.rounds.length ?? 0) + 1
                  : editingRound + 1,
            },
          )
        }}
      </h1>
      <button
        v-if="screen === 'board'"
        type="button"
        :aria-label="t('utilities.settings')"
        @click="setup(true)"
      >
        ⚙
      </button>
    </header>
    <p v-if="storageError" role="alert" class="utility-alert">
      {{ t('utilities.storageError') }}
    </p>
    <section v-if="confirmDiscard" class="utility-confirm" role="alert">
      <p>{{ t('utilities.discardQuestion') }}</p>
      <button @click="confirmDiscard = false">
        {{ t('utilities.keepEditing') }}</button><button @click="discard">
        {{ t('utilities.discard') }}
      </button>
    </section>
    <template v-if="screen === 'list'">
      <p class="utility-subtitle">{{ t('utilities.subtitle') }}</p>
      <section class="utility-feature">
        <svg viewBox="0 0 80 80" aria-hidden="true">
          <path d="M22 16h36v52H14V16h8m0-8v16m28-16v16M24 36h24M24 46h14" />
          <path class="gold-stroke" d="m40 57 8 8 18-20" />
        </svg>
        <h2>{{ t('utilities.calculator') }}</h2>
        <p>{{ t('utilities.description') }}</p>
        <button class="primary utility-wide" @click="setup()">
          {{ t('utilities.start') }}
        </button>
      </section>
      <h2 v-if="books.length">{{ t('utilities.resume') }}</h2>
      <button
        v-for="saved in [...books].reverse()"
        :key="saved.id"
        class="utility-saved"
        @click="
          selected = saved.id;
          navigate('board');
        "
      >
        <span
          ><strong>{{ saved.title }}</strong
          ><small
            >{{ t('utilities.savedRound', { count: saved.rounds.length }) }} ·
            {{ totals(saved).join(' : ') }}</small
          ></span
        ><span class="utility-pill">{{ t('utilities.continue') }}</span>
      </button>
      <p v-if="books.length >= 30" class="muted">
        {{ t('utilities.bookLimit') }}
      </p>
      <p class="utility-foot">{{ t('utilities.localHint') }}</p>
    </template>
    <form
      v-else-if="screen === 'setup'"
      class="utility-form"
      @submit.prevent="saveSettings"
    >
      <label
        >{{ t('utilities.matchName')
        }}<input v-model="title" required maxlength="40"
      /></label>
      <div class="utility-columns">
        <label v-for="(_, i) in teams" :key="i"
          >{{ t(i === 0 ? 'utilities.teamA' : 'utilities.teamB')
          }}<input v-model="teams[i]" required maxlength="20"
        /></label>
      </div>
      <label
        >{{ t('utilities.target')
        }}<input
          v-model.number="target"
          type="number"
          min="100"
          max="10000"
          step="1"
          required
          inputmode="numeric"
      /></label>
      <p class="muted">{{ t('utilities.rulesHint') }}</p>
      <button class="primary utility-wide" :disabled="!validSettings">
        {{ t(editingSettings ? 'utilities.save' : 'utilities.start') }}
      </button>
      <button
        v-if="editingSettings"
        type="button"
        class="utility-wide"
        @click="confirmDelete = true"
      >
        {{ t('utilities.delete') }}
      </button>
      <section v-if="confirmDelete" class="utility-confirm" role="alert">
        <p>{{ t('utilities.deleteQuestion') }}</p>
        <button type="button" @click="confirmDelete = false">
          {{ t('utilities.cancel') }}</button><button
          type="button"
          @click="removeBook"
        >
          {{ t('utilities.delete') }}
        </button>
      </section>
    </form>
    <template v-else-if="screen === 'board' && book">
      <p class="utility-subtitle">{{ book.title }}</p>
      <div class="utility-columns">
        <div
          v-for="(name, i) in book.teams"
          :key="i"
          class="utility-score"
          :class="{ blue: i === 1 }"
        >
          <span>{{ name }}</span><strong>{{ sum[i] }}</strong>
        </div>
      </div>
      <p class="utility-target">
        {{ t('utilities.targetPoints', { count: book.target }) }}
      </p>
      <p
        v-if="Math.max(...sum) >= book.target"
        class="utility-confirm"
        role="status"
      >
        {{
          t(sum[0] === sum[1] ? 'utilities.tie' : 'utilities.winner', {
            team: book.teams[sum[0]! > sum[1]! ? 0 : 1],
          })
        }}
      </p>
      <table class="utility-table">
        <thead>
          <tr>
            <th>{{ t('utilities.round') }}</th>
            <th>{{ book.teams[0] }}</th>
            <th>{{ book.teams[1] }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(round, i) in book.rounds" :key="i">
            <th>
              <button
                :aria-label="t('utilities.editRound', { count: i + 1 })"
                @click="openRound(i)"
              >
                {{ i + 1 }} <span aria-hidden="true">✎</span>
              </button>
            </th>
            <td>{{ signed(roundScore(round)[0]) }}</td>
            <td>{{ signed(roundScore(round)[1]) }}</td>
          </tr>
        </tbody>
      </table>
      <p v-if="!book.rounds.length" class="utility-empty">
        {{ t('utilities.empty') }}
      </p>
      <button
        v-if="book.rounds.length"
        class="utility-wide"
        @click="openRound(book.rounds.length - 1)"
      >
        {{ t('utilities.editPrevious') }}
      </button>
      <div class="utility-bottom">
        <button
          class="primary utility-wide"
          :disabled="book.rounds.length >= 200"
          @click="openRound()"
        >
          {{ t('utilities.addRound') }}
        </button>
        <p class="utility-foot">{{ t('utilities.localHint') }}</p>
      </div>
    </template>
    <form
      v-else-if="screen === 'round' && book"
      class="utility-form"
      @submit.prevent="saveRound"
    >
      <div class="utility-segment">
        <button
          type="button"
          :aria-pressed="draft.triple === null"
          @click="draft.triple = null"
        >
          {{ t('utilities.normal') }}</button><button
          type="button"
          :aria-pressed="draft.triple !== null"
          @click="
            draft.triple = 0;
            draft.cards = [100, 100];
          "
        >
          {{ t('utilities.triple') }}
        </button>
      </div>
      <fieldset>
        <legend>
          {{
            t(
              draft.triple === null
                ? 'utilities.cards'
                : 'utilities.tripleWinner',
            )
          }}
        </legend>
        <div v-if="draft.triple === null" class="utility-columns score-inputs">
          <div v-for="(name, i) in book.teams" :key="i" class="score-field">
            <label :for="`offline-card-points-${i}`"
              >{{ name }}
              <small v-if="i === 1">{{ t('utilities.autoCalculated') }}</small>
            </label>
            <div class="score-input-shell" :class="{ automatic: i === 1 }">
              <input
                :id="`offline-card-points-${i}`"
                :value="Number.isFinite(draft.cards[i]) ? draft.cards[i] : ''"
                :readonly="i === 1"
                :tabindex="i === 1 ? -1 : 0"
                type="text"
                inputmode="numeric"
                enterkeyhint="done"
                required
                @input="setCardPoints($event)"
                @blur="finishCardPoints"
                @keydown.enter.prevent="finishCardPoints"
              />
              <button
                v-if="i === 0"
                type="button"
                :aria-label="t('utilities.toggleSign')"
                @click="toggleSign"
              >
                ±
              </button>
            </div>
          </div>
        </div>
        <div v-else class="utility-segment">
          <button
            v-for="(name, i) in book.teams"
            :key="i"
            type="button"
            :aria-pressed="draft.triple === i"
            @click="draft.triple = i as 0 | 1"
          >
            {{ name }}
          </button>
        </div>
        <p class="muted">
          {{
            t(
              draft.triple === null
                ? 'utilities.cardsHint'
                : 'utilities.tripleHint',
            )
          }}
        </p>
      </fieldset>
      <fieldset>
        <legend>{{ t('utilities.declarations') }}</legend>
        <p class="muted declaration-hint">
          {{ t('utilities.declarationHint') }}
        </p>
        <div
          v-for="(d, i) in draft.declarations"
          :key="i"
          class="utility-declaration"
        >
          <label
            >{{ t('utilities.player')
            }}<input v-model="d.player" required maxlength="20"
          /></label>
          <div class="utility-segment">
            <button
              v-for="(name, team) in book.teams"
              :key="team"
              type="button"
              :aria-pressed="d.team === team"
              @click="d.team = team as 0 | 1"
            >
              {{ name }}
            </button>
          </div>
          <div class="utility-columns">
            <div class="utility-segment">
              <button
                v-for="value in [100, 200] as const"
                :key="value"
                type="button"
                :aria-pressed="d.value === value"
                @click="d.value = value"
              >
                {{ t(value === 100 ? 'utilities.small' : 'utilities.large') }}
              </button>
            </div>
            <div class="utility-segment">
              <button
                type="button"
                :aria-pressed="d.success"
                @click="d.success = true"
              >
                {{ t('utilities.success') }}</button><button
                type="button"
                :aria-pressed="!d.success"
                @click="d.success = false"
              >
                {{ t('utilities.failure') }}
              </button>
            </div>
          </div>
          <button
            type="button"
            class="utility-remove"
            @click="draft.declarations.splice(i, 1)"
          >
            {{ t('utilities.remove') }}
          </button>
        </div>
        <button
          type="button"
          class="utility-wide"
          :disabled="draft.declarations.length >= 6"
          @click="
            draft.declarations.push({
              player: defaultPlayer(),
              team: 0,
              value: 100,
              success: false,
            })
          "
        >
          {{ t('utilities.addDeclaration') }}
        </button>
      </fieldset>
      <p v-if="!canSaveRound" role="status" class="utility-alert">
        {{ t('utilities.invalidRound') }}
      </p>
      <div class="utility-preview">
        <strong>{{ t('utilities.thisRound') }}</strong>
        <div v-for="(name, i) in book.teams" :key="i">
          <span>{{ name }}</span><strong>{{ signed(preview[i]!) }}</strong>
        </div>
      </div>
      <button class="primary utility-wide" :disabled="!canSaveRound">
        {{ t('utilities.confirm') }}
      </button>
    </form>
  </main>
</template>
<style scoped>
.utilities {
  max-width: 640px;
  margin: 0 auto;
  padding: 20px 16px 32px;
  min-height: 80dvh;
}
.utility-nav {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 24px;
}
.utility-nav h1 {
  flex: 1;
  margin: 0;
  font-size: clamp(1.2rem, 4vw, 1.6rem);
  outline: none;
}
.utility-nav button {
  min-width: 44px;
  padding: 10px;
}
.utility-subtitle,
.utility-foot,
.utility-target {
  color: var(--muted);
  text-align: center;
}
.utility-feature {
  background: var(--panel);
  padding: 32px 24px;
  border-radius: 16px;
  text-align: center;
  margin: 24px 0 32px;
}
.utility-feature svg {
  width: 80px;
  fill: none;
  stroke: var(--ink);
  stroke-width: 4;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.gold-stroke {
  stroke: var(--lime);
}
.utility-feature h2 {
  font-size: 1.5rem;
  margin: 20px 0 10px;
}
.utility-feature p {
  color: var(--muted);
  margin-bottom: 28px;
}
.utility-wide {
  width: 100%;
  min-height: 52px;
}
.utility-saved {
  display: flex;
  width: 100%;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  text-align: start;
  padding: 18px;
  background: var(--panel);
  margin: 12px 0;
}
.utility-saved span {
  min-width: 0;
  overflow-wrap: anywhere;
}
.utility-saved small {
  display: block;
  color: var(--muted);
  margin-top: 8px;
}
.utility-pill {
  background: var(--lime);
  color: #122538;
  padding: 10px;
  border-radius: 8px;
  flex-shrink: 0;
}
.utility-foot {
  font-size: 0.85rem;
  margin: 24px 0 0;
}
.utility-columns {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}
.utility-score {
  background: var(--lime);
  color: #122538;
  border-radius: 14px;
  text-align: center;
  padding: 20px 8px;
  overflow-wrap: anywhere;
}
.utility-score.blue {
  background: var(--coral);
}
.utility-score span {
  font-weight: 700;
}
.utility-score strong {
  display: block;
  font-size: clamp(2rem, 8vw, 3.5rem);
  font-variant-numeric: tabular-nums;
}
.utility-table {
  width: 100%;
  table-layout: fixed;
  border-collapse: collapse;
  margin: 28px 0;
}
.utility-table th,
.utility-table td {
  border: 1px solid #ffffff30;
  padding: 12px 6px;
  text-align: center;
  overflow-wrap: anywhere;
}
.utility-table td:nth-child(2) {
  color: var(--lime);
  background: #f2b44f10;
}
.utility-table td:nth-child(3) {
  color: var(--coral);
  background: #90b2d210;
}
.utility-table td {
  font-weight: 700;
  font-size: 1.2rem;
}
.utility-table button {
  padding: 6px;
  min-height: 44px;
}
.utility-bottom {
  margin-top: 32px;
}
.utility-empty {
  text-align: center;
  color: var(--muted);
  padding: 28px 0;
}
.utility-form {
  display: grid;
  gap: 24px;
}
.utility-form label {
  display: grid;
  gap: 8px;
  min-width: 0;
}
.utility-form input {
  width: 100%;
  min-width: 0;
  padding: 14px;
  border: 1px solid #ffffff55;
  border-radius: 8px;
  color: var(--ink);
  background: #102539;
  font-size: 1.1rem;
}
.utility-form fieldset {
  min-width: 0;
  border: 0;
  padding: 0;
  margin: 0;
}
.utility-form legend {
  font-size: 1.25rem;
  font-weight: 700;
  margin-bottom: 14px;
}
.utility-segment {
  display: flex;
  border: 1px solid #ffffff40;
  border-radius: 9px;
  overflow: hidden;
}
.utility-segment button {
  flex: 1;
  min-width: 0;
  border: 0;
  border-radius: 0;
  padding: 12px 6px;
  font-size: 0.95rem;
  overflow-wrap: anywhere;
}
.utility-segment button[aria-pressed='true'] {
  background: var(--lime);
  color: #122538;
}
.utility-declaration {
  display: grid;
  gap: 12px;
  border: 1px solid #ffffff30;
  background: var(--panel);
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 14px;
}
.utility-remove {
  justify-self: end;
}
.utility-preview {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 20px 12px;
  border: 1px solid #ffffff40;
  border-radius: 12px;
  background: var(--panel);
}
.utility-preview div {
  text-align: center;
  min-width: 0;
  overflow-wrap: anywhere;
}
.utility-preview div strong {
  display: block;
  color: var(--lime);
  font-size: 1.6rem;
}
.utility-preview div:last-child strong {
  color: var(--coral);
}
.utility-alert {
  color: #ffd1a6;
}
.utility-confirm {
  padding: 16px;
  border: 1px solid var(--lime);
  border-radius: 10px;
  margin-bottom: 16px;
}
.utility-confirm button {
  margin: 4px;
}
.utilities :focus-visible {
  outline: 3px solid var(--coral);
  outline-offset: 3px;
}
.utility-target {
  margin: 16px 0 24px;
}
@media (max-width: 400px) {
  .utility-declaration > .utility-columns {
    grid-template-columns: 1fr;
  }
}
@media (min-width: 900px) {
  .utilities {
    padding-top: 32px;
  }
}
</style>

<style scoped>
.score-inputs {
  align-items: start;
}
.utility-form .score-field > label {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  gap: 4px;
  min-height: 28px;
  margin-bottom: 8px;
}
.score-field small {
  font-size: 0.75rem;
  color: var(--coral);
  font-weight: 400;
  white-space: nowrap;
}
.score-input-shell {
  display: flex;
  align-items: center;
  gap: 4px;
  height: 64px;
  padding: 6px;
  border: 1px solid #ffffff55;
  border-radius: 10px;
  background: #102539;
}
.score-input-shell:focus-within {
  outline: 2px solid var(--coral);
  outline-offset: 2px;
}
.score-input-shell input {
  flex: 1;
  width: 0;
  height: 100%;
  padding: 8px;
  border: 0;
  border-radius: 4px;
  font-size: 1.6rem;
  font-variant-numeric: tabular-nums;
  background: transparent;
  outline: none;
}
.score-input-shell button {
  flex: 0 0 44px;
  width: 44px;
  min-height: 44px;
  padding: 0;
  font-size: 1.2rem;
  background: var(--panel);
}
.score-input-shell.automatic {
  background: var(--panel);
  border-color: var(--line);
}
.score-input-shell.automatic input {
  color: var(--coral);
}
.utility-form fieldset > .muted {
  margin: 10px 0 0;
  font-size: 0.875rem;
  line-height: 1.6;
}
.utility-form fieldset > .declaration-hint {
  margin: 0 0 12px;
}
.utility-form legend {
  margin-bottom: 12px;
}
</style>
