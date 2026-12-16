<script setup lang="ts">
// The header's "Update to 1.29" button (desktop app only). Pressing it opens the
// dialog and starts the download; while it runs the button shows how far it is.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useUpdate } from '@/composables/useUpdate'

const update = useUpdate()
const { t } = useI18n()
const label = computed(() => {
  const s = update.state.value
  if (s.status === 'downloading') return t('update.button.downloading', { percent: update.percent.value })
  if (s.status === 'verifying') return t('update.button.checking')
  return t('update.button.updateTo', { version: s.latest ?? '' })
})
</script>

<template>
  <button
    v-if="update.offered.value"
    class="update-btn"
    type="button"
    aria-haspopup="dialog"
    @click="update.openAndDownload()"
  >
    {{ label }}
  </button>
</template>

<style scoped>
.update-btn {
  display: inline-flex;
  align-items: center;
  min-height: var(--target);
  padding: 0 var(--sp-4);
  border: 2px solid var(--mode);
  border-radius: 999px;
  background: var(--mode-soft);
  color: var(--mode);
  font: inherit;
  font-weight: 700;
  font-size: var(--text-sm);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  cursor: pointer;
}
.update-btn:hover {
  background: var(--mode);
  color: var(--paper);
}
</style>
