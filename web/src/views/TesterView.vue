<script setup lang="ts">
/**
 * The QuadStick tester: what the device reports, live, on its photo, and a
 * guided check of every tube one at a time. Practice as much as checking.
 *
 * The browser reads the QuadStick over WebHID (tester/hid.ts); the page decodes
 * the raw reports (tester/decode.ts) with the spec the API generates alongside
 * the `qstest` profile (core/qsprofile/tester.py), and runs the guided test
 * (tester/guided.ts). Nothing is stored and nothing is sent to the device.
 */
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, type Download } from '@/api/client'
import { describe as errorText } from '@/api/errors'
import ExportChecklist from '@/components/ExportChecklist.vue'
import TesterPhoto from '@/components/TesterPhoto.vue'
import { saveBlob } from '@/composables/useDownload'
import { openExternal } from '@/composables/useExternalLink'
import { isDesktop } from '@/desktop'
import { ledSentence, ledsFor } from '@/device/layout'
import {
  actionKey, activeInputs, describe, hat, HAT_RELEASED, isMouthTube, litTubes, modeOf, rawButtons,
  sideTubeFor, stickOf, type Report, type TesterInput, type TesterSpec, type Tube,
} from '@/tester/decode'
import { GuidedTest, type SectionName, type Step } from '@/tester/guided'
import { unsupportedReason, useQuadStickHid } from '@/tester/hid'

const { t, te, locale } = useI18n()

const spec = shallowRef<TesterSpec | null>(null)
const loadError = ref('')
const test = ref<GuidedTest | null>(null)

/** The side tube flashes when the mode changes: the report never shows it. */
const FLASH_MS = 900
const flash = ref<{ action: 'sip' | 'puff'; until: number } | null>(null)
const clock = ref(performance.now())
let lastMode: number | null = null

function onReport(r: Report) {
  const sp = spec.value
  if (!sp) return
  const m = modeOf(sp, r)
  if (m && lastMode !== null && m.n !== lastMode) {
    const action = sideTubeFor(lastMode, m.n, sp.modes.length)
    if (action) flash.value = { action, until: performance.now() + FLASH_MS }
  }
  if (m) lastMode = m.n
  test.value?.report({ mode: m, active: activeInputs(m, r), stick: stickOf(r) })
}

const hid = useQuadStickHid(onReport)
const why = unsupportedReason()
const desktop = isDesktop()

// ---- what the latest report says ---------------------------------------------
const report = computed(() => hid.report.value)
const mode = computed(() => (spec.value && report.value ? modeOf(spec.value, report.value) : null))
const active = computed(() => (report.value ? activeInputs(mode.value, report.value) : []))
const stick = computed(() => (report.value ? stickOf(report.value) : null))
const buttons = computed(() => (report.value ? rawButtons(report.value) : []))

const lit = computed(() => {
  const on: Partial<Record<Tube, Pick<TesterInput, 'action' | 'level'>>> = spec.value
    ? litTubes(spec.value, active.value)
    : {}
  const f = flash.value
  if (f && clock.value < f.until && !on.side) on.side = { action: f.action, level: 'hard' }
  return on
})

const pct = (v: number) => `${v >= 0 ? '+' : ''}${Math.round(v * 100)}%`
/** "+50% right", or just "+2%" near the centre. */
function toward(v: number, plus: 'right' | 'up', minus: 'left' | 'down') {
  const dir = v > 0.05 ? plus : v < -0.05 ? minus : null
  return dir ? t(`tester.live.toward.${dir}`, { pct: pct(v) }) : pct(v)
}
const stickWords = computed(() => {
  const s = stick.value
  if (!s) return '—'
  return t('tester.live.stick', {
    x: s.rx,
    xPct: toward(s.x, 'right', 'left'),
    y: s.ry,
    yPct: toward(s.y, 'up', 'down'),
  })
})

/** The buttons a profile that is not qstest pressed: PlayStation names, the symbols in words. */
const WORDED = ['square', 'cross', 'circle', 'triangle', 'touchpad'] as const
function buttonName(id: string) {
  const worded = WORDED.find((w) => w === id)
  return worded ? t(`tester.button.${worded}`) : id
}

// ---- the guided test ---------------------------------------------------------
const step = computed<Step | null>(() => test.value?.step ?? null)
const result = computed(() => test.value?.result ?? null)
const wrongMode = computed(
  () => step.value && step.value.kind !== 'mode' && report.value && mode.value?.n !== step.value.mode,
)

/** What the photo rings: the asked input, or the LEDs of the mode to go to. */
const target = computed(() => {
  const st = step.value
  if (!st || !spec.value || result.value?.ok === true) return null
  if (st.kind === 'mode') return { mode: st.mode }
  if (st.kind === 'input') {
    const input = spec.value.inputs[st.input]
    return input ? { input } : null
  }
  return null
})

/**
 * A test mode's name or help. The API sends them in English (core/qsprofile/tester.py,
 * where the names are also the mode names written to qstest.csv, so they stay English
 * there); the page says them in its own language by mode number. English, or a mode
 * the language has no words for, shows the API's text.
 */
function specText(m: { n: number; name: string; help: string }, part: 'name' | 'help') {
  const key = `tester.testMode.${m.n}.${part}`
  return locale.value === 'en' || !te(key) ? m[part] : t(key)
}

function modeName(n: number) {
  const m = spec.value?.modes.find((x) => x.n === n)
  return m ? specText(m, 'name') : ''
}

function sectionName(name: SectionName) {
  return t(`tester.guided.section.${name.toLowerCase() as Lowercase<SectionName>}`)
}

/** The asked input, split so the page can colour the sip / puff part. */
function instruction(st: Step) {
  if (st.kind !== 'input' || !spec.value) return null
  const i = spec.value.inputs[st.input]
  if (!i || i.action === 'press') return null
  const [first, second] = i.tubes
  const tube = (x: Tube | undefined) => (isMouthTube(x) ? t(`tester.tube.${x}`) : (x ?? ''))
  return {
    action: i.action,
    what: t(`tester.guided.askAction.${actionKey(i)}`),
    keypath:
      first === 'side'
        ? 'tester.guided.askSide'
        : i.tubes.length > 1
          ? 'tester.guided.askTwo'
          : 'tester.guided.askOne',
    tube: tube(first),
    first: tube(first),
    second: tube(second),
  }
}

const results = computed(() =>
  test.value ? [...test.value.results.entries()].sort((a, b) => a[0] - b[0]) : [],
)

let timer = 0
onMounted(async () => {
  try {
    spec.value = await api.testerSpec()
    test.value = new GuidedTest(spec.value)
  } catch (e) {
    loadError.value = errorText(e)
  }
  // Ends quiet attempts, moves on after a pass, and lets the side-tube flash expire.
  timer = window.setInterval(() => {
    clock.value = performance.now()
    test.value?.tick()
  }, 50)
})
onBeforeUnmount(() => window.clearInterval(timer))

// ---- the qstest profile --------------------------------------------------------
const exported = ref<Download | null>(null)
const exportError = ref('')
async function downloadProfile() {
  exportError.value = ''
  try {
    const d = await api.exportTesterProfile()
    void saveBlob(d.blob, d.filename, d.exportPath)
    exported.value = d
  } catch (e) {
    exportError.value = errorText(e)
  }
}

function openInBrowser() {
  openExternal('/tester')
}
const here = typeof window !== 'undefined' ? `${window.location.origin}/tester` : '/tester'
</script>

<template>
  <div class="stack">
    <header>
      <h1>{{ t('tester.title') }}</h1>
      <p class="lede">{{ t('tester.lede') }}</p>
    </header>

    <p v-if="loadError" class="banner--error" role="alert">
      {{ t('tester.loadError', { error: loadError }) }}
    </p>

    <ol class="setup">
      <li class="card">
        <h2>{{ t('tester.setup.profileTitle') }}</h2>
        <i18n-t keypath="tester.setup.profileText" tag="p" scope="global">
          <template #file><span class="mono">qstest.csv</span></template>
        </i18n-t>
        <button class="btn" type="button" @click="downloadProfile">
          {{ t('tester.setup.download', { file: 'qstest.csv' }) }}
        </button>
        <p v-if="exportError" class="banner--error" role="alert">{{ exportError }}</p>
      </li>
      <li class="card">
        <h2>{{ t('tester.setup.connectTitle') }}</h2>
        <template v-if="why === 'insecure'">
          <p class="warn">{{ t('tester.setup.insecure') }}</p>
        </template>
        <template v-else-if="why === 'browser' && desktop">
          <p>{{ t('tester.setup.desktopNoUsb') }}</p>
          <button class="btn btn--primary" type="button" @click="openInBrowser">
            {{ t('tester.setup.openInBrowser') }}
          </button>
          <i18n-t keypath="tester.setup.copyAddress" tag="p" class="hint" scope="global">
            <template #address><span class="mono">{{ here }}</span></template>
          </i18n-t>
        </template>
        <template v-else-if="why === 'browser'">
          <p class="warn">{{ t('tester.setup.browserNoUsb') }}</p>
        </template>
        <template v-else>
          <p v-if="hid.connected.value" class="ok" role="status">
            {{ t('tester.setup.connected', { device: hid.device.value?.productName || 'QuadStick' }) }}
          </p>
          <p v-else>{{ t('tester.setup.plugIn') }}</p>
          <div class="row">
            <button
              v-if="!hid.connected.value"
              class="btn btn--primary"
              type="button"
              @click="hid.connect"
            >
              {{ t('tester.setup.connect') }}
            </button>
            <button v-else class="btn btn--quiet" type="button" @click="hid.disconnect">
              {{ t('tester.setup.disconnect') }}
            </button>
          </div>
          <p v-if="hid.error.value" class="banner--error" role="alert">{{ hid.error.value }}</p>
        </template>
      </li>
    </ol>

    <div class="layout">
      <figure class="device">
        <TesterPhoto :mode="mode?.n ?? null" :lit="lit" :stick="stick" :target="target" />
        <figcaption>
          <span class="key"><i class="sw sw--sip" /> {{ t('tester.legend.sip') }}</span>
          <span class="key"><i class="sw sw--puff" /> {{ t('tester.legend.puff') }}</span>
          <span class="key"><i class="sw sw--soft" /> {{ t('tester.legend.gentle') }}</span>
          <span class="key"><i class="sw sw--aim" /> {{ t('tester.legend.next') }}</span>
        </figcaption>
      </figure>

      <div class="panel">
        <section class="card" aria-labelledby="mode-h">
          <h2 id="mode-h" class="label">{{ t('tester.mode.heading') }}</h2>
          <template v-if="!report">
            <p class="big">—</p>
            <p class="hint">
              {{ hid.connected.value ? t('tester.mode.waiting') : t('tester.mode.notConnected') }}
            </p>
          </template>
          <template v-else-if="mode">
            <p class="big">
              <b>{{ mode.n }}</b> {{ specText(mode, 'name') }}
            </p>
            <p>{{ specText(mode, 'help') }}</p>
            <p class="hint">{{ t('tester.mode.leds', { leds: ledSentence(ledsFor(mode.n)) }) }}</p>
          </template>
          <template v-else>
            <p class="big"><b>?</b> {{ t('tester.mode.notQstest') }}</p>
            <p v-if="hat(report) !== HAT_RELEASED">
              {{ t('tester.mode.notQstestHat', { hat: hat(report) }) }}
            </p>
            <p v-else>{{ t('tester.mode.notQstestText') }}</p>
          </template>
        </section>

        <section class="card guided" aria-labelledby="guided-h">
          <h2 id="guided-h" class="label">
            {{ t('tester.guided.heading') }}
            <span v-if="test && step">
              {{
                t('tester.guided.progress', {
                  section: sectionName(step.section),
                  step: test.idx + 1,
                  total: test.plan.length,
                })
              }}</span>
          </h2>

          <div aria-live="polite">
            <template v-if="test && step">
              <i18n-t v-if="step.kind === 'mode'" keypath="tester.guided.askMode" tag="p" class="ask" scope="global">
                <template #mode><b>{{ t('tester.guided.modeN', { n: step.mode }) }}</b></template>
                <template #name>{{ modeName(step.mode) }}</template>
              </i18n-t>
              <i18n-t v-else-if="step.kind === 'joy'" keypath="tester.guided.askJoy" tag="p" class="ask" scope="global">
                <template #direction><b>{{ t(`tester.guided.allTheWay.${step.dir}`) }}</b></template>
              </i18n-t>
              <i18n-t
                v-else-if="instruction(step)"
                :keypath="instruction(step)!.keypath"
                tag="p"
                class="ask"
                scope="global"
              >
                <template #action><span :class="instruction(step)?.action">{{ instruction(step)?.what }}</span></template>
                <template #tube>{{ instruction(step)?.tube }}</template>
                <template #first>{{ instruction(step)?.first }}</template>
                <template #second>{{ instruction(step)?.second }}</template>
              </i18n-t>
              <i18n-t v-else keypath="tester.guided.askLip" tag="p" class="ask" scope="global">
                <template #lipButton><b>{{ t('tester.guided.lipButton') }}</b></template>
              </i18n-t>

              <i18n-t v-if="wrongMode" keypath="tester.guided.wrongMode" tag="p" class="warn" scope="global">
                <template #mode><b>{{ t('tester.guided.modeN', { n: step.mode }) }}</b></template>
              </i18n-t>
              <p v-else-if="step.kind === 'mode'" class="hint">
                {{ t('tester.guided.hintMode', { n: step.mode }) }}
              </p>
              <p v-else-if="step.kind === 'joy'" class="hint">{{ t('tester.guided.hintJoy') }}</p>
              <p v-else class="hint">{{ t('tester.guided.hintInput') }}</p>

              <p v-if="result?.ok === true" class="verdict ok">
                ✓ {{ t('tester.guided.registered', { got: result.got }) }}
              </p>
              <p v-else-if="result?.ok === false" class="verdict bad">
                ✗ {{ t('tester.guided.notAsked', { got: result.got }) }}
              </p>
            </template>
            <p v-else-if="test?.finished" class="ask">
              {{ t('tester.guided.done', { passed: test.passed, total: test.results.size }) }}
            </p>
            <p v-else class="hint">{{ t('tester.guided.intro') }}</p>
          </div>

          <div v-if="test" class="row buttons">
            <button class="btn btn--primary" type="button" @click="test.start()">
              {{ test.running ? t('tester.guided.startAgain') : t('tester.guided.start') }}
            </button>
            <template v-if="test.running">
              <button class="btn" type="button" @click="test.skip()">{{ t('tester.guided.skip') }}</button>
              <button class="btn" type="button" :disabled="test.idx === 0" @click="test.back()">
                {{ t('tester.guided.back') }}
              </button>
            </template>
          </div>
          <div v-if="test && !test.running" class="row buttons">
            <span class="hint">{{ t('tester.guided.oneSection') }}</span>
            <button
              v-for="s in test.sections"
              :key="s.name"
              class="btn btn--small"
              type="button"
              @click="test.start(s.name)"
            >
              {{ s.mode }} · {{ sectionName(s.name) }}
            </button>
          </div>
        </section>

        <section class="card" aria-labelledby="live-h">
          <h2 id="live-h" class="label">{{ t('tester.live.heading') }}</h2>
          <ul v-if="report && mode && active.length && spec" class="live">
            <li v-for="id in active" :key="id" :class="spec.inputs[id]?.action">
              {{ describe(spec, id) }}
            </li>
          </ul>
          <p v-else-if="report && !mode && buttons.length" class="live">
            {{
              t('tester.live.buttons', {
                list: buttons.map(buttonName).join(t('tester.live.buttonSeparator')),
              })
            }}
          </p>
          <p v-else class="hint">{{ report ? t('tester.live.nothing') : '—' }}</p>
          <i18n-t keypath="tester.live.joystick" tag="p" class="stick" scope="global">
            <template #value><b class="mono">{{ stickWords }}</b></template>
          </i18n-t>
        </section>

        <section v-if="results.length" class="card" aria-labelledby="results-h">
          <h2 id="results-h" class="label">{{ t('tester.results.heading') }}</h2>
          <table class="results">
            <thead>
              <tr>
                <th>{{ t('tester.results.number') }}</th>
                <th>{{ t('tester.results.asked') }}</th>
                <th>{{ t('tester.results.registered') }}</th>
                <th><span class="sr-only">{{ t('tester.results.outcome') }}</span></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="[i, r] in results" :key="i">
                <td>{{ i + 1 }}</td>
                <td>{{ r.asked }}</td>
                <td>{{ r.got }}</td>
                <td :class="r.ok === true ? 'ok' : r.ok === false ? 'bad' : 'skip'">
                  {{ r.ok === true ? '✓' : r.ok === false ? '✗' : t('tester.results.skipped') }}
                </td>
              </tr>
            </tbody>
          </table>
        </section>
      </div>
    </div>

    <ExportChecklist
      :open="exported !== null"
      :download="exported"
      profile-name="qstest"
      @close="exported = null"
    />
  </div>
</template>

<style scoped>
.setup > li,
.panel > .card {
  padding: var(--sp-4) var(--sp-5);
}
.setup h2 {
  margin: 0;
  font-size: var(--text-lg);
}

.lede {
  font-size: var(--text-lg);
  color: var(--ink-soft);
  max-width: 46rem;
}

.setup {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(20rem, 1fr));
  gap: var(--sp-4);
  margin: 0;
  padding: 0;
  list-style: none;
  counter-reset: setup;
}
.setup > li {
  counter-increment: setup;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--sp-3);
}
.setup h2::before {
  content: counter(setup) '. ';
  color: var(--mode);
}
.setup p {
  margin: 0;
}

.layout {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(20rem, 1fr);
  gap: var(--sp-5);
  align-items: start;
}
@media (max-width: 900px) {
  .layout {
    grid-template-columns: 1fr;
  }
}

.device {
  margin: 0;
  position: sticky;
  top: var(--sp-4);
  background: var(--paper-sunk);
  border-radius: var(--radius-lg);
  padding: var(--sp-3);
}
.device figcaption {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-4);
  justify-content: center;
  font-size: var(--text-sm);
  color: var(--ink-soft);
}
.key {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-2);
}
.sw {
  display: inline-block;
  width: 1rem;
  height: 1rem;
  border-radius: 50%;
}
.sw--sip {
  background: var(--sip);
}
.sw--puff {
  background: var(--puff);
}
.sw--soft {
  background: var(--sip);
  opacity: 0.35;
}
.sw--aim {
  border: 3px solid #d9a900;
}

.panel {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
}
.panel .card > p {
  margin: var(--sp-2) 0 0;
}
.label {
  font-size: var(--text-xs);
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--ink-soft);
  margin: 0;
}
.big {
  font-size: var(--text-xl);
  font-weight: 700;
}
.big b {
  font-size: var(--text-2xl);
  margin-right: var(--sp-2);
  color: var(--mode);
}

.ask {
  font-size: var(--text-xl);
  font-weight: 700;
  line-height: 1.25;
}
.ask .sip,
.ask .puff {
  text-transform: uppercase;
}
.verdict {
  font-weight: 700;
}
.ok {
  color: var(--ok);
  font-weight: 700;
}
.bad {
  color: var(--error);
}
.warn {
  color: var(--warning);
  font-weight: 600;
}
.buttons {
  flex-wrap: wrap;
  gap: var(--sp-2);
  margin-top: var(--sp-3);
  align-items: center;
}

.live {
  margin: var(--sp-2) 0 0;
  padding: 0;
  list-style: none;
  font-size: var(--text-lg);
  font-weight: 700;
}
.live li.press {
  color: var(--ink);
}
.stick {
  color: var(--ink-soft);
}
.stick b {
  color: var(--ink);
  font-weight: 600;
}

.results {
  width: 100%;
  border-collapse: collapse;
  font-size: var(--text-sm);
  margin-top: var(--sp-2);
}
.results th {
  text-align: left;
  color: var(--ink-soft);
  font-weight: 600;
  padding: var(--sp-1);
}
.results td {
  padding: var(--sp-1);
  border-top: 1px solid var(--line);
  vertical-align: top;
}
.results td.skip {
  color: var(--ink-soft);
}
</style>
