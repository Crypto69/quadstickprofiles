<script setup lang="ts">
// Put profiles from the Profiles page onto the QuadStick, in place of the ones on it
// now. Desktop apps only: a web page cannot write to a USB drive, so the NAS keeps
// the export-and-copy steps.
//
// Tick the profiles, see the drive's new numbered list, press one button. The app
// then backs the drive up (the same backup as "Back up the QuadStick"), exports each
// profile through the ordinary export (which refuses one with errors), and hands the
// files to the shell, which writes them and flushes (desktop/desktop_api.py
// `replace_profiles`). Only the profile files swap; prefs.csv and the rest stay.
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import FileLeds from './FileLeds.vue'
import ModalDialog from './ModalDialog.vue'
import RichText from './RichText.vue'
import { api } from '@/api/client'
import type { Backup, ProfileSummary } from '@/api/types'
import { backupWhen, blobToBase64, planReplace } from '@/lib/driveFiles'
import { useBackupsStore } from '@/stores/backups'
import { shellMessage as say, useDriveStore } from '@/stores/drive'

const { t } = useI18n()
const drive = useDriveStore()
const backups = useBackupsStore()

const open = ref(false)
const loading = ref(false)
const profiles = ref<ProfileSummary[]>([])
const ticked = ref<Set<number>>(new Set())
const phase = ref<'choose' | 'working' | 'done'>('choose')
/** What it is doing now: a message key, so the words follow the language menu. */
const step = ref<
  'drive.replace.steps.backingUp' | 'drive.replace.steps.preparing' | 'drive.replace.steps.writing'
>('drive.replace.steps.backingUp')
const error = ref('')
/** The backup taken just before writing: the drive as it was. */
const before = ref<Backup | null>(null)

const errorsIn = (p: ProfileSummary) => p.validation?.errors ?? 0

async function start() {
  open.value = true
  phase.value = 'choose'
  error.value = ''
  before.value = null
  loading.value = true
  try {
    profiles.value = await api.listProfiles({ validate: true })
    // Tick every profile that can go on, once per file name: the list is newest
    // first, so of two called cod.csv the one edited last is ticked.
    const names = new Set<string>()
    const on = new Set<number>()
    for (const p of profiles.value) {
      const name = p.csv_filename.toLowerCase()
      if (errorsIn(p) || names.has(name) || name.includes('prefs.csv')) continue
      names.add(name)
      on.add(p.id)
    }
    ticked.value = on
  } catch (e) {
    error.value = say(e)
  } finally {
    loading.value = false
  }
}

function toggle(id: number) {
  const next = new Set(ticked.value)
  if (next.has(id)) next.delete(id)
  else next.add(id)
  ticked.value = next
}

const chosen = computed(() => profiles.value.filter((p) => ticked.value.has(p.id)))
const plan = computed(() =>
  planReplace(
    (drive.state?.files ?? []).map((f) => f.path),
    chosen.value.map((p) => p.csv_filename),
  ),
)
const canWrite = computed(
  () => drive.found && !loading.value && phase.value === 'choose' && plan.value.problems.length === 0,
)

async function write() {
  if (!canWrite.value) return
  phase.value = 'working'
  error.value = ''
  before.value = null
  try {
    step.value = 'drive.replace.steps.backingUp'
    const files = await drive.read()
    if (!files) throw new Error(t('drive.replace.notPluggedIn'))
    before.value = await api.createBackup(files)
    backups.added(before.value)

    step.value = 'drive.replace.steps.preparing'
    const out: { name: string; data: string }[] = []
    for (const p of chosen.value) {
      const dl = await api.exportCsv(p.id) // refuses a profile with errors
      out.push({ name: p.csv_filename, data: await blobToBase64(dl.blob) })
    }

    step.value = 'drive.replace.steps.writing'
    await drive.write(out)
    phase.value = 'done'
  } catch (e) {
    error.value = say(e)
    phase.value = 'choose'
  }
}
</script>

<template>
  <button
    class="btn btn--small btn--primary"
    type="button"
    :disabled="!drive.found"
    :title="
      drive.found
        ? ''
        : drive.needsPermission
          ? t('drive.replace.chooseFirstTip')
          : t('drive.replace.plugInFirstTip')
    "
    @click="start"
  >
    {{ t('drive.replace.open') }}
  </button>

  <ModalDialog :open="open" :title="t('drive.replace.title')" @close="open = false">
    <div v-if="phase === 'done'" class="stack" role="status">
      <p class="saved">
        {{ t('drive.replace.done', { n: plan.after.length }, plan.after.length) }}
      </p>
      <RichText
        v-if="before"
        tag="p"
        :text="t('drive.replace.before', { when: backupWhen(before.created_at) })"
      />
      <p>
        <b>{{ t('drive.replace.unplug') }}</b>
        {{ t('drive.powersOn') }}
      </p>
    </div>

    <p v-else-if="phase === 'working'" class="working" role="status">{{ t(step) }}</p>

    <div v-else class="stack">
      <p>{{ t('drive.replace.intro') }}</p>
      <p v-if="loading" role="status">{{ t('drive.replace.loading') }}</p>
      <p v-else-if="profiles.length === 0 && !error">
        {{ t('drive.replace.none') }}
      </p>

      <fieldset v-else-if="profiles.length" class="choices">
        <legend>{{ t('drive.replace.legend') }}</legend>
        <template v-for="p in profiles" :key="p.id">
          <div v-if="errorsIn(p)" class="choice blocked">
            <span>
              <b>{{ p.name }}</b>
              <small class="mono">{{ p.csv_filename }}</small>
              <i18n-t
                keypath="drive.replace.hasErrors"
                tag="small"
                class="why"
                scope="global"
                :plural="errorsIn(p)"
              >
                <template #n>{{ errorsIn(p) }}</template>
                <template #fix>
                  <RouterLink :to="{ name: 'profile', params: { id: p.id } }">
                    {{ t('drive.replace.fixIt') }}
                  </RouterLink>
                </template>
              </i18n-t>
            </span>
          </div>
          <label v-else class="choice" :class="{ on: ticked.has(p.id) }">
            <input type="checkbox" :checked="ticked.has(p.id)" @change="toggle(p.id)" />
            <span>
              <b>{{ p.name }}</b>
              <small class="mono">{{ p.csv_filename }}</small>
              <small v-if="p.game">{{ p.game }}</small>
            </span>
          </label>
        </template>
      </fieldset>

      <div v-if="!loading && profiles.length" class="after">
        <h3>{{ t('drive.replace.afterTitle') }}</h3>
        <ol v-if="plan.after.length" class="after-list">
          <li v-for="(name, i) in plan.after" :key="name">
            <span class="num">{{ i + 1 }}</span>
            <FileLeds :n="i + 1" />
            <span class="mono">{{ name }}</span>
            <small v-if="name === 'default.csv' && plan.keptDefault">
              {{ t('drive.replace.alreadyThere') }}
            </small>
          </li>
        </ol>
        <i18n-t v-if="plan.keptDefault" keypath="drive.replace.keptDefault" tag="p" class="hint" scope="global">
          <template #file><span class="mono">default.csv</span></template>
        </i18n-t>
        <i18n-t v-if="plan.removed.length" keypath="drive.replace.removed" tag="p" class="hint" scope="global">
          <template #files><span class="mono">{{ plan.removed.join(', ') }}</span></template>
        </i18n-t>
        <i18n-t keypath="drive.replace.othersStay" tag="p" class="hint" scope="global">
          <template #file><span class="mono">prefs.csv</span></template>
        </i18n-t>
      </div>

      <ul v-if="plan.problems.length && !loading && profiles.length" class="banner banner--warn">
        <li v-for="m in plan.problems" :key="m">{{ m }}</li>
      </ul>
      <p v-if="!drive.found" class="banner banner--warn">
        {{ drive.needsPermission ? t('drive.replace.chooseFirst') : t('drive.replace.plugInFirst') }}
      </p>
    </div>

    <div v-if="error" class="banner banner--error" role="alert">
      <p>{{ error }}</p>
      <RichText
        v-if="before"
        tag="p"
        :text="t('drive.replace.errorBackup', { when: backupWhen(before.created_at) })"
      />
    </div>

    <template #actions>
      <button class="btn" type="button" :disabled="phase === 'working'" @click="open = false">
        {{ phase === 'done' ? t('drive.replace.close') : t('drive.replace.cancel') }}
      </button>
      <button
        v-if="phase !== 'done'"
        class="btn btn--primary"
        type="button"
        :disabled="!canWrite"
        @click="write"
      >
        {{ t('drive.replace.write', { n: chosen.length }, chosen.length) }}
      </button>
    </template>
  </ModalDialog>
</template>

<style scoped>
.saved {
  color: var(--ok);
  font-weight: 600;
}
.working {
  font-weight: 600;
}
.banner {
  margin: 0;
  padding: var(--sp-3);
  border-radius: var(--radius);
}
.banner p {
  margin: 0 0 var(--sp-1);
}
ul.banner {
  padding-left: 1.75em;
}
.banner--error {
  margin-top: var(--sp-3);
  background: var(--error-soft);
  color: var(--error);
}
.banner--warn {
  background: var(--warning-soft);
  color: var(--warning);
}

.choices {
  margin: 0;
  padding: 0;
  border: 0;
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
}
.choices legend {
  padding: 0 0 var(--sp-2);
  font-size: var(--text-xs);
  font-weight: 700;
  color: var(--ink-soft);
}

/* The whole label is the target: one click anywhere on it ticks that profile. */
.choice {
  display: flex;
  align-items: flex-start;
  gap: var(--sp-3);
  min-height: var(--target);
  padding: var(--sp-3);
  border: 1px solid var(--line);
  border-radius: var(--radius);
}
label.choice {
  cursor: pointer;
}
.choice.on {
  border-color: var(--mode);
  background: var(--mode-soft);
}
.choice:focus-within {
  outline: var(--focus);
  outline-offset: var(--focus-offset);
}
.choice.blocked {
  border-style: dashed;
}
.choice input {
  width: 20px;
  height: 20px;
  margin-top: 2px;
  flex: none;
}
.choice b,
.choice small {
  display: block;
}
.choice small {
  color: var(--ink-soft);
  font-size: var(--text-sm);
}
.choice .why {
  color: var(--error);
}

.after h3 {
  margin: 0 0 var(--sp-2);
  font-size: var(--text-base);
}
.after p {
  margin: var(--sp-2) 0 0;
}
.after-list {
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
}
.after-list li {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
}
.after-list .num {
  width: 2rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
</style>
