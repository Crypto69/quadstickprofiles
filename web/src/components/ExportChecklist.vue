<script setup lang="ts">
// The last step of getting a profile onto the QuadStick stays manual on purpose.
// This is the checklist for it: what was written, where it went, and
// the physical steps on the device — including the two things that can go wrong.
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import ModalDialog from './ModalDialog.vue'
import type { Download } from '@/api/client'
import { saveBlob, useSavesWithDialog } from '@/composables/useDownload'
import { isDesktop } from '@/desktop'
import { ledSentence, ledsFor } from '@/device/layout'

const { t } = useI18n()

/** A worked example of the LED rule, from the same table the screen and card use. */
const example = (n: number) => t('checklist.example', { leds: ledSentence(ledsFor(n)), n })

const props = defineProps<{
  open: boolean
  download: Download | null
  profileName: string
}>()
const emit = defineEmits<{ close: [] }>()

const done = ref<Set<number>>(new Set())

// A fresh export is a fresh checklist.
watch(
  () => props.download,
  () => {
    done.value = new Set()
  },
)

const steps = computed(() => [
  {
    title: t('checklist.copyTitle', { file: props.download?.filename ?? t('checklist.theFile') }),
    detail: t('checklist.copyDetail'),
  },
  { title: t('checklist.defaultTitle'), detail: t('checklist.defaultDetail') },
  { title: t('checklist.ejectTitle'), detail: t('checklist.ejectDetail') },
  {
    title: t('checklist.pickTitle'),
    detail: t('checklist.pickDetail', { ex7: example(7), ex12: example(12), ex16: example(16) }),
  },
  { title: t('checklist.gameTitle'), detail: t('checklist.gameDetail') },
])

const allDone = computed(() => done.value.size === steps.value.length)

function toggle(i: number) {
  const next = new Set(done.value)
  if (next.has(i)) next.delete(i)
  else next.add(i)
  done.value = next
}

// In the desktop build the file is already on disk, so the button shows it instead —
// or, in the Mac App Store build, opens the Save dialog again.
const desktop = isDesktop()
const asksWhere = useSavesWithDialog()

/** Where the file is now: from the first save, then from "Save the file again". */
const savedAgain = ref<string | null | undefined>(undefined)
watch(
  () => props.download,
  () => (savedAgain.value = undefined),
)
const savedPath = computed(() =>
  savedAgain.value !== undefined ? savedAgain.value : props.download?.savedPath,
)

async function saveAgain() {
  if (!props.download) return
  const r = await saveBlob(props.download.blob, props.download.filename, props.download.exportPath)
  if (r.how === 'saved') savedAgain.value = r.path
}

const againLabel = computed(() => {
  if (!desktop) return t('checklist.saveAgain')
  if (!asksWhere.value) return t('checklist.showInFolder')
  return savedPath.value ? t('checklist.saveAnother') : t('checklist.saveFile')
})
</script>

<template>
  <ModalDialog :open="open" :title="t('checklist.title')" @close="emit('close')">
    <i18n-t v-if="download" keypath="checklist.madeFrom" tag="p" scope="global">
      <template #file><b>{{ download.filename }}</b></template>
      <template #profile><b>{{ profileName }}</b></template>
    </i18n-t>
    <i18n-t v-if="desktop && savedPath" keypath="checklist.savedTo" tag="p" class="hint" scope="global">
      <template #path><span class="mono">{{ savedPath }}</span></template>
    </i18n-t>
    <i18n-t
      v-else-if="desktop && savedPath === null"
      keypath="checklist.notSaved"
      tag="p"
      class="hint"
      scope="global"
    >
      <template #button><b>{{ t('checklist.saveFile') }}</b></template>
    </i18n-t>
    <i18n-t
      v-else-if="!desktop && download?.exportPath"
      keypath="checklist.serverWrote"
      tag="p"
      class="hint"
      scope="global"
    >
      <template #path><span class="mono">{{ download.exportPath }}</span></template>
    </i18n-t>

    <ol class="steps">
      <li v-for="(s, i) in steps" :key="i" :class="{ done: done.has(i) }">
        <label>
          <input type="checkbox" :checked="done.has(i)" @change="toggle(i)" />
          <span>
            <b>{{ s.title }}</b>
            <span class="detail">{{ s.detail }}</span>
          </span>
        </label>
      </li>
    </ol>

    <p v-if="allDone" class="all-done" role="status">{{ t('checklist.allDone') }}</p>

    <template #actions>
      <button v-if="download" class="btn" type="button" @click="saveAgain">
        {{ againLabel }}
      </button>
      <button class="btn btn--primary" type="button" @click="emit('close')">
        {{ t('checklist.done') }}
      </button>
    </template>
  </ModalDialog>
</template>

<style scoped>
.steps {
  list-style: none;
  margin: var(--sp-4) 0 0;
  padding: 0;
  counter-reset: step;
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
}

.steps li {
  counter-increment: step;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--paper);
}
.steps li.done {
  background: var(--ok-soft);
  border-color: var(--ok);
}

/* The whole row is the target: one pointer, nothing to hold. */
.steps label {
  display: flex;
  gap: var(--sp-3);
  align-items: flex-start;
  min-height: var(--target);
  padding: var(--sp-3);
  cursor: pointer;
}

.steps input {
  flex: none;
  width: 22px;
  height: 22px;
  margin-top: 2px;
  accent-color: var(--ok);
}

.steps b::before {
  content: counter(step) '. ';
  color: var(--ink-faint);
}

.detail {
  display: block;
  margin-top: 2px;
  font-size: var(--text-sm);
  color: var(--ink-soft);
}

.all-done {
  margin: var(--sp-4) 0 0;
  font-weight: 700;
  color: var(--ok);
}
</style>
