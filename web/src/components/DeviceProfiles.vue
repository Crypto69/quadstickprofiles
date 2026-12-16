<script setup lang="ts">
// What is on the QuadStick: each profile with its file number and the status lights
// that pick it (long hard sip, joystick until the lights match, lip). Files 1 to 16
// light like modes 1 to 16, from the table the editor and the printed card use; the
// profile switch then carries on to file 32 (`fileLedsFor`).
//
// The desktop app reads the drive itself, live, every few seconds. A browser cannot,
// so there — and in the desktop app while the QuadStick is unplugged — the list is
// what the newest backup holds, and says so.
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import FileLeds from './FileLeds.vue'
import ReplaceDrive from './ReplaceDrive.vue'
import { MAX_SELECTABLE_FILES } from '@/device/layout'
import { backupWhen, profilesOnDrive, skippedByTheSwitch } from '@/lib/driveFiles'
import { useBackupsStore } from '@/stores/backups'
import { shellMessage, useDriveStore } from '@/stores/drive'

/** How often the desktop app looks at the drive again. */
const LOOK_EVERY_MS = 3000

const { t } = useI18n()
const store = useBackupsStore()
const drive = useDriveStore()
const latest = computed(() => store.latest)

/** Live from the drive when the desktop app can see it; otherwise the newest backup. */
const fromDrive = computed(() => drive.live && drive.found)
const paths = computed(() =>
  fromDrive.value
    ? (drive.state?.files ?? []).map((f) => f.path)
    : (latest.value?.files.map((f) => f.path) ?? []),
)

let timer: ReturnType<typeof setInterval> | undefined
onMounted(() => {
  if (!drive.live) return
  void drive.refresh()
  timer = setInterval(() => void drive.refresh(), LOOK_EVERY_MS)
})
onUnmounted(() => clearInterval(timer))

const chooseError = ref('')
async function chooseDrive() {
  chooseError.value = ''
  try {
    await drive.choose()
  } catch (e) {
    chooseError.value = shellMessage(e)
  }
}

const rows = computed(() =>
  profilesOnDrive(paths.value).map((name, i) => ({
    n: i + 1,
    name,
    reachable: i + 1 <= MAX_SELECTABLE_FILES,
  })),
)
const skipped = computed(() => skippedByTheSwitch(paths.value))
</script>

<template>
  <section class="card on-device" aria-labelledby="on-device-title">
    <h2 id="on-device-title">{{ t('device.profiles.title') }}</h2>

    <!-- The desktop app: what it sees on the drive, or what to plug in. -->
    <div v-if="drive.live" class="drive">
      <i18n-t v-if="drive.found" keypath="device.profiles.reading" tag="p" role="status" scope="global">
        <template #name><b>{{ drive.state?.name }}</b></template>
      </i18n-t>
      <i18n-t
        v-else-if="drive.needsPermission"
        keypath="device.profiles.needsPermission"
        tag="p"
        role="status"
        scope="global"
      >
        <template #name><b>{{ drive.state?.name }}</b></template>
        <template #choose><b>{{ t('device.profiles.chooseDrive') }}</b></template>
        <template #open><b>{{ t('device.profiles.openButton') }}</b></template>
      </i18n-t>
      <i18n-t v-else-if="drive.state" keypath="device.profiles.plugIn" tag="p" role="status" scope="global">
        <template #name><b>{{ drive.state.name }}</b></template>
      </i18n-t>
      <button
        class="btn btn--small"
        :class="{ 'btn--primary': drive.needsPermission }"
        type="button"
        @click="chooseDrive"
      >
        {{ drive.found ? t('device.profiles.useDifferentDrive') : t('device.profiles.chooseDrive') }}
      </button>
      <ReplaceDrive v-if="drive.writable" />
    </div>
    <p v-if="chooseError || drive.error" class="banner banner--error" role="alert">
      {{ chooseError || drive.error }}
    </p>

    <p v-if="!fromDrive && !store.loaded" role="status">{{ t('device.profiles.loading') }}</p>
    <p v-else-if="!fromDrive && !latest" class="hint">
      {{ drive.live ? t('device.profiles.emptyLive') : t('device.profiles.emptyBrowser') }}
    </p>
    <template v-else>
      <p class="hint">
        <template v-if="fromDrive" />
        <i18n-t v-else-if="latest && drive.live" keypath="device.profiles.untilThen" scope="global">
          <template #when><b>{{ backupWhen(latest.created_at) }}</b></template>
        </i18n-t>
        <i18n-t v-else-if="latest" keypath="device.profiles.fromBackup" scope="global">
          <template #when><b>{{ backupWhen(latest.created_at) }}</b></template>
        </i18n-t>
        {{ t('device.profiles.howToPick') }}
      </p>

      <p v-if="rows.length === 0">
        {{ fromDrive ? t('device.profiles.noneOnDrive') : t('device.profiles.noneInBackup') }}
      </p>

      <table v-else class="list">
        <thead>
          <tr>
            <th scope="col" class="num">{{ t('device.profiles.fileHeading') }}</th>
            <th scope="col" class="lights-head">
              <span class="sr-only">{{ t('device.profiles.lightsHeading') }}</span>
              <span class="leds" aria-hidden="true">
                <span v-for="i in 5" :key="i" class="led-num">{{ i }}</span>
              </span>
            </th>
            <th scope="col">{{ t('device.profiles.profileHeading') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in rows" :key="r.name">
            <td class="num">{{ r.n }}</td>
            <td>
              <FileLeds :n="r.n" />
              <small v-if="!r.reachable" class="past">
                {{ t('device.profiles.pastMax', { max: MAX_SELECTABLE_FILES }) }}
              </small>
            </td>
            <td class="mono name">{{ r.name }}</td>
          </tr>
        </tbody>
      </table>

      <i18n-t v-if="skipped.length" keypath="device.profiles.skipped" tag="p" class="hint skipped" scope="global">
        <template #files><span class="mono">{{ skipped.join(', ') }}</span></template>
        <template #prefs><span class="mono">prefs.csv</span></template>
      </i18n-t>
    </template>
  </section>
</template>

<style scoped>
.on-device {
  padding: var(--sp-4);
}
.on-device h2 {
  margin: 0 0 var(--sp-1);
  font-size: var(--text-lg);
}
.on-device p {
  margin: 0 0 var(--sp-2);
}
.drive {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-2) var(--sp-3);
  margin-bottom: var(--sp-2);
}
.drive p {
  margin: 0;
}
.banner--error {
  padding: var(--sp-3);
  border-radius: var(--radius);
  background: var(--error-soft);
  color: var(--error);
}

.list {
  border-collapse: collapse;
  width: 100%;
  max-width: 40rem;
}
.list th,
.list td {
  padding: var(--sp-2) var(--sp-3);
  text-align: left;
  vertical-align: middle;
  border-bottom: 1px solid var(--line);
}
.list th {
  font-size: var(--text-xs);
  font-weight: 700;
  color: var(--ink-soft);
}
.num {
  width: 3.5rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.list td.num {
  font-size: var(--text-lg);
}
.name {
  overflow-wrap: anywhere;
}

/* The header's numbers sit over the five lights (FileLeds.vue): same gap, same width. */
.leds {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}
.led-num {
  width: 16px;
  flex: none;
  text-align: center;
}
.past {
  display: block;
  color: var(--ink-soft);
}
.on-device p.skipped {
  margin-top: var(--sp-3);
}
</style>
