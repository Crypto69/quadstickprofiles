<script setup lang="ts">
// The "Update available" dialog (desktop app only): what is new, the download with
// its progress, and what to do once it is checked. Closing it does not stop the
// download; the header button keeps showing how far it is.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import ModalDialog from './ModalDialog.vue'
import { useUpdate } from '@/composables/useUpdate'
import { parseNotes } from '@/lib/releaseNotes'

const update = useUpdate()
const { t, n } = useI18n()
const s = update.state

const app = computed(() => s.value.app || 'QuadStick Profile Studio')
const title = computed(() =>
  ['idle', 'checking', 'current'].includes(s.value.status) || !s.value.latest
    ? t('update.title.check')
    : t('update.title.available'),
)
const notes = computed(() => parseNotes(s.value.notes ?? ''))
/** Megabytes in the page's language: one decimal under 10 MB, none above. */
function mb(bytes = 0) {
  const digits = bytes < 1e7 ? 1 : 0
  return n(bytes / 1e6, { minimumFractionDigits: digits, maximumFractionDigits: digits })
}
const showAgain = computed(() =>
  s.value.os === 'windows' ? t('update.showZipAgain') : t('update.showDiskImageAgain'),
)

function tryAgain() {
  if (s.value.latest) void update.download()
  else update.check()
}
</script>

<template>
  <ModalDialog
    :open="update.dialogOpen.value"
    :title="title"
    described-by="update-status"
    @close="update.close()"
  >
    <div class="update">
      <div id="update-status" role="status" aria-live="polite">
        <p v-if="s.status === 'checking'">{{ t('update.looking') }}</p>
        <p v-else-if="s.status === 'current' || (s.status === 'idle' && !s.latest)">
          {{ t('update.newest', { app, version: s.current ?? '' }) }}
        </p>
        <template v-else-if="s.latest">
          <p class="lead">
            <strong>{{ t('update.available', { app, version: s.latest }) }}</strong>
            {{ t('update.youHave', { version: s.current ?? '' }) }}
          </p>
          <template v-if="s.status === 'downloading'">
            <progress :value="update.percent.value" max="100" :aria-label="t('update.progressLabel')">
              {{ t('update.percent', { percent: update.percent.value }) }}
            </progress>
            <p class="hint">{{ t('update.downloadingSize', { received: mb(s.received), size: mb(s.size) }) }}</p>
          </template>
          <p v-else-if="s.status === 'verifying'">{{ t('update.verifying') }}</p>
          <p v-else-if="s.status === 'ready'" class="ready">{{ s.message }}</p>
        </template>
        <p v-if="s.status === 'error'" class="error">{{ s.message }}</p>
      </div>

      <div class="actions">
        <button
          v-if="s.status === 'available'"
          class="btn btn--primary"
          type="button"
          @click="update.download()"
        >
          {{ t('update.download') }}
        </button>
        <button
          v-else-if="s.status === 'downloading'"
          class="btn"
          type="button"
          @click="update.cancel()"
        >
          {{ t('update.cancel') }}
        </button>
        <button
          v-else-if="s.status === 'ready'"
          class="btn btn--primary"
          type="button"
          @click="update.download()"
        >
          {{ showAgain }}
        </button>
        <button v-else-if="s.status === 'error'" class="btn btn--primary" type="button" @click="tryAgain">
          {{ t('update.tryAgain') }}
        </button>
        <a
          v-if="s.page && (s.latest || s.status === 'error')"
          class="btn btn--quiet"
          :href="s.page"
          target="_blank"
          rel="noopener noreferrer"
          >{{ t('update.releasePage') }}</a
        >
      </div>

      <section v-if="s.latest && notes.length" class="notes" :aria-label="t('update.whatsNew')">
        <h3>{{ t('update.whatsNewIn', { version: s.latest }) }}</h3>
        <template v-for="(b, i) in notes" :key="i">
          <h4 v-if="b.kind === 'heading'">
            <template v-for="(p, j) in b.parts" :key="j">{{ p.text }}</template>
          </h4>
          <p v-else-if="b.kind === 'para'">
            <template v-for="(p, j) in b.parts" :key="j">
              <strong v-if="p.kind === 'bold'">{{ p.text }}</strong>
              <code v-else-if="p.kind === 'code'">{{ p.text }}</code>
              <a v-else-if="p.kind === 'link'" :href="p.href" target="_blank" rel="noopener noreferrer">{{
                p.text
              }}</a>
              <template v-else>{{ p.text }}</template>
            </template>
          </p>
          <ul v-else>
            <li v-for="(item, k) in b.items" :key="k">
              <template v-for="(p, j) in item" :key="j">
                <strong v-if="p.kind === 'bold'">{{ p.text }}</strong>
                <code v-else-if="p.kind === 'code'">{{ p.text }}</code>
                <a v-else-if="p.kind === 'link'" :href="p.href" target="_blank" rel="noopener noreferrer">{{
                  p.text
                }}</a>
                <template v-else>{{ p.text }}</template>
              </template>
            </li>
          </ul>
        </template>
      </section>
    </div>
  </ModalDialog>
</template>

<style scoped>
.update p {
  margin: 0 0 var(--sp-3);
  line-height: 1.55;
}
.lead {
  font-size: var(--text-lg);
}
.ready {
  padding: var(--sp-3);
  border-left: 4px solid var(--ok);
  background: var(--ok-soft);
}
.error {
  padding: var(--sp-3);
  border-left: 4px solid var(--error);
  background: var(--error-soft);
  color: var(--error);
}
.hint {
  color: var(--ink-soft);
  font-size: var(--text-sm);
  font-variant-numeric: tabular-nums;
}
progress {
  display: block;
  width: 100%;
  height: 16px;
  margin: 0 0 var(--sp-2);
  accent-color: var(--mode);
}
.actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  margin: 0 0 var(--sp-4);
}
.actions a {
  display: inline-flex;
  align-items: center;
  min-height: var(--target);
}
.notes {
  border-top: 1px solid var(--line);
  padding-top: var(--sp-3);
}
.notes h3 {
  margin: 0 0 var(--sp-2);
  color: var(--ink-soft);
  font-size: var(--text-sm);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
.notes h4 {
  margin: var(--sp-3) 0 var(--sp-1);
  font-size: var(--text-md, 1rem);
}
.notes ul {
  margin: 0 0 var(--sp-3);
  padding-left: var(--sp-5);
  line-height: 1.55;
}
</style>
