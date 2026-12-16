<script setup lang="ts">
/**
 * The device page. First the drive: back it up or restore it, and what the newest
 * backup says is on it. Then the QuadStick's own settings — its `prefs.csv`. These
 * apply to every profile, so the page explains the precedence up front and is honest
 * that the file has to be copied across by hand like any other.
 */
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { useI18n } from 'vue-i18n'
import BottomBar from '@/components/BottomBar.vue'
import DeviceProfiles from '@/components/DeviceProfiles.vue'
import DriveBackups from '@/components/DriveBackups.vue'
import FindingsList from '@/components/FindingsList.vue'
import ModalDialog from '@/components/ModalDialog.vue'
import PreferencesEditor from '@/components/PreferencesEditor.vue'
import RichText from '@/components/RichText.vue'
import type { Download } from '@/api/client'
import { deliver } from '@/composables/useDownload'
import { isDesktop } from '@/desktop'
import { useFilePicker } from '@/composables/useFilePicker'
import { useCatalogStore } from '@/stores/catalog'
import { usePrefsStore } from '@/stores/prefs'

const { t } = useI18n()
const catalog = useCatalogStore()
const prefs = usePrefsStore()

const exported = ref<Download | null>(null)
const desktop = isDesktop()

onMounted(async () => {
  await catalog.load().catch(() => {})
  // Judge the settings against the owner's firmware unless a page already chose one.
  if (prefs.firmware === null) prefs.firmware = catalog.catalog?.default_firmware ?? null
  await prefs.load()
})

const firmwares = computed(() => catalog.catalog?.firmware_versions ?? [])

/**
 * A different firmware means a different set of drive-hiding modes, so the API
 * re-checks the saved settings. Unsaved edits stay put: the next save is judged
 * against the new firmware anyway.
 */
function firmwareChanged() {
  if (!prefs.dirty) void prefs.load()
}

/**
 * The drive warning is decided here from the catalog, live against the value on
 * screen, not by matching the API's prose: whether an emulation mode hides the
 * flash drive is a fact of the firmware table, and prefs.csv applies at every
 * boot, so a mistake here would hide the drive for every profile.
 */
const emulationValue = computed(() => prefs.values.enable_DS3_emulation ?? '')
const emulationNumber = computed(() => {
  const raw = emulationValue.value.trim()
  return /^\d+$/.test(raw) ? Number(raw) : null
})
/** true: hides the drive. false: stays visible. null: unknown firmware, cannot tell. */
const driveWarning = computed(() =>
  catalog.hidesFlashDrive(
    emulationNumber.value,
    prefs.firmware ?? catalog.catalog?.default_firmware ?? 0,
  ),
)

const { fileInput, pickFile, onFileChosen } = useFilePicker((file) => prefs.importFile(file))

async function doExport() {
  const dl = await prefs.exportFile()
  if (!dl) return
  exported.value = dl
  const done = await deliver(dl)
  if (exported.value?.blob === dl.blob) exported.value = done
}
</script>

<template>
  <div class="stack">
    <h1 class="page-title">{{ t('settings.page.title') }}</h1>

    <DriveBackups />

    <DeviceProfiles />

    <header class="head">
      <div>
        <h2>{{ t('settings.page.heading') }}</h2>
        <p class="lede">{{ t('settings.page.lede') }}</p>
      </div>
      <div class="spacer" />
      <button class="btn" type="button" @click="pickFile">
        {{ t('settings.page.importButton', { file: 'prefs.csv' }) }}
      </button>
      <button
        class="btn"
        type="button"
        :disabled="!prefs.canExport"
        :title="prefs.canExport ? '' : t('settings.page.exportDisabled')"
        @click="doExport"
      >
        {{ t('settings.page.exportButton', { file: 'prefs.csv' }) }}
      </button>
      <input
        ref="fileInput"
        class="sr-only"
        type="file"
        accept=".csv"
        :aria-label="t('settings.page.chooseFile', { file: 'prefs.csv' })"
        @change="onFileChosen"
      />
    </header>

    <ol class="precedence">
      <i18n-t keypath="settings.precedence.device" tag="li" scope="global">
        <template #here><b>{{ t('settings.precedence.here') }}</b></template>
        <template #file><span class="mono">prefs.csv</span></template>
        <template #link>
          <RouterLink to="/learn/settings">{{ t('settings.precedence.howItWorks') }}</RouterLink>
        </template>
      </i18n-t>
      <RichText tag="li" :text="t('settings.precedence.profile')" />
      <RichText tag="li" :text="t('settings.precedence.mode')" />
    </ol>

    <p v-if="prefs.error" class="banner--error" role="alert">{{ prefs.error }}</p>

    <div v-if="prefs.refused" class="banner--error">
      <p><b>{{ t('settings.page.notSaved') }}</b></p>
      <FindingsList :validation="prefs.refused" />
    </div>

    <div class="field firmware">
      <label for="prefs-fw">{{ t('settings.page.firmwareLabel') }}</label>
      <select id="prefs-fw" v-model.number="prefs.firmware" class="input" @change="firmwareChanged">
        <option v-for="f in firmwares" :key="f" :value="f">{{ f }}</option>
      </select>
      <p class="hint">
        {{ t('settings.page.firmwareHint', { firmware: catalog.catalog?.default_firmware ?? 2373 }) }}
      </p>
    </div>

    <p v-if="driveWarning" class="warn">
      {{ t('settings.page.driveHidden', { mode: emulationValue, firmware: prefs.firmware ?? '' }) }}
    </p>
    <p v-else-if="driveWarning === null" class="warn">
      {{ t('settings.page.driveUnknown', { mode: emulationValue, firmware: prefs.firmware ?? '' }) }}
    </p>

    <p v-if="prefs.loading" role="status">{{ t('settings.page.loading') }}</p>

    <template v-else>
      <PreferencesEditor
        :values="prefs.values"
        :inherited-from="t('settings.page.inheritedFrom')"
        @update="prefs.set"
      />

      <section v-if="prefs.validation?.findings.length" class="card pad">
        <h2>{{ t('settings.page.checks') }}</h2>
        <FindingsList :validation="prefs.validation" :collapse-info="false" />
      </section>
    </template>
  </div>

  <BottomBar :severity="prefs.validation?.errors ? 'error' : null">
    <p class="msg">
      <template v-if="prefs.dirty">{{ t('settings.bar.notSavedYet') }}</template>
      <template v-else>{{ t('settings.bar.savedExport') }}</template>
    </p>
    <div class="spacer" />
    <button
      class="btn btn--small"
      type="button"
      :disabled="!prefs.dirty || prefs.saving"
      @click="prefs.revert()"
    >
      {{ t('settings.bar.undo') }}
    </button>
    <button
      class="btn btn--small btn--primary"
      type="button"
      :disabled="!prefs.dirty || prefs.saving"
      @click="prefs.save()"
    >
      {{ prefs.saving ? t('settings.bar.saving') : prefs.dirty ? t('settings.bar.save') : t('settings.bar.saved') }}
    </button>
  </BottomBar>

  <ModalDialog
    :open="exported !== null"
    :title="t('settings.exported.title')"
    @close="exported = null"
  >
    <i18n-t v-if="exported" keypath="settings.exported.wasSaved" tag="p" scope="global">
      <template #file><b>{{ exported.filename }}</b></template>
    </i18n-t>
    <p v-if="exported?.exportPath" class="hint">
      <template v-if="desktop">
        <i18n-t v-if="exported.savedPath" keypath="settings.exported.savedTo" scope="global">
          <template #path><span class="mono">{{ exported.savedPath }}</span></template>
        </i18n-t>
        <template v-else-if="exported.savedPath === null">{{ t('settings.exported.cancelled') }}</template>
      </template>
      <i18n-t v-else keypath="settings.exported.serverWrote" scope="global">
        <template #path><span class="mono">{{ exported.exportPath }}</span></template>
      </i18n-t>
    </p>
    <ol class="steps">
      <i18n-t keypath="settings.exported.stepCopy" tag="li" scope="global">
        <template #file><span class="mono">prefs.csv</span></template>
      </i18n-t>
      <i18n-t keypath="settings.exported.stepReplug" tag="li" scope="global">
        <template #file><span class="mono">joystick.bin</span></template>
      </i18n-t>
      <i18n-t keypath="settings.exported.stepDefault" tag="li" scope="global">
        <template #file><span class="mono">default.csv</span></template>
      </i18n-t>
    </ol>
    <template #actions>
      <button class="btn btn--primary" type="button" @click="exported = null">{{ t('settings.exported.done') }}</button>
    </template>
  </ModalDialog>
</template>

<style scoped>
.stack {
  padding-bottom: 5rem;
}

.head {
  display: flex;
  align-items: flex-end;
  gap: var(--sp-3);
  flex-wrap: wrap;
}
.page-title {
  margin: 0;
}
.head h2 {
  margin: var(--sp-3) 0 var(--sp-1);
}
.lede {
  margin: 0;
  color: var(--ink-soft);
  max-width: 44rem;
}

.precedence {
  margin: 0;
  padding-left: 1.4rem;
  font-size: var(--text-sm);
}
.precedence li {
  margin-bottom: 2px;
}

.firmware {
  max-width: 24rem;
}

.banner--error {
  padding: var(--sp-3);
  border-radius: var(--radius);
  background: var(--error-soft);
  color: var(--error);
}
.banner--error p {
  margin: 0 0 var(--sp-2);
}
.warn {
  margin: 0;
  padding: var(--sp-3);
  border-radius: var(--radius);
  background: var(--warning-soft);
  color: var(--warning);
  font-weight: 600;
  font-size: var(--text-sm);
}

.pad {
  padding: var(--sp-4);
}
.pad h2 {
  margin-top: 0;
  font-size: var(--text-lg);
}

.steps {
  padding-left: 1.4rem;
}
.steps li {
  margin-bottom: var(--sp-2);
}

.msg {
  margin: 0;
  font-size: var(--text-sm);
  font-weight: 600;
}
</style>
