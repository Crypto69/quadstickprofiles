<script setup lang="ts">
/**
 * One Learn page. The content is inline rather than in a CMS because it is nine
 * pages that change when the hardware facts change, and those facts live in docs/
 * beside it. Every number here traces to docs/ or a fixture. The words are in
 * locales/<lang>/learn.json (`learn.pages.<topic>.*`), one key per paragraph.
 */
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import FunctionDemo from '@/components/FunctionDemo.vue'
import RichText from '@/components/RichText.vue'
import frontPhoto from '@/assets/front.webp'
import rearPhoto from '@/assets/rear.webp'
import ps5Photo from '@/assets/ps5-controller.webp'
import { ledSentence, ledsFor } from '@/device/layout'
import { FUNCTION_DEMOS, PATTERNS, TOPICS, topicBySlug } from '@/learn/topics'
import { useCatalogStore } from '@/stores/catalog'

const props = defineProps<{ slug: string }>()

const { t } = useI18n()

const catalog = useCatalogStore()

// The safety page quotes the firmware table from the catalog, so make sure it is
// loaded even when someone lands here directly from a link.
onMounted(() => {
  catalog.load().catch(() => {
    /* App.vue shows the connection banner */
  })
})

/** One control for all nine animations, rather than nine buttons down the page. */
const playDemos = ref(true)
const reduceMotion = ref(false)
onMounted(() => {
  reduceMotion.value = window.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches ?? false
})

const topic = computed(() => topicBySlug(props.slug))
const index = computed(() => TOPICS.findIndex((t) => t.slug === props.slug))
const prev = computed(() => (index.value > 0 ? TOPICS[index.value - 1] : null))
const next = computed(() => TOPICS[index.value + 1] ?? null)

const hiddenModes = computed(() => catalog.catalog?.hidden_drive_modes ?? {})
const emulationModes = computed(() => catalog.catalog?.emulation_modes ?? {})
const limits = computed(() => catalog.catalog?.limits ?? null)

/** All sixteen modes, each with its lights and the same thing in words. */
const ledRows = computed(() =>
  Array.from({ length: limits.value?.max_modes ?? 16 }, (_, i) => {
    const n = i + 1
    const lamps = ledsFor(n)
    return { n, lamps, words: ledSentence(lamps) }
  }),
)
</script>

<template>
  <article v-if="topic" class="topic">
    <p class="crumb"><RouterLink to="/learn">{{ t('learn.common.crumb') }}</RouterLink></p>
    <h1>{{ topic.title }}</h1>
    <p class="lede">{{ topic.blurb }}</p>

    <!-- 1 ------------------------------------------------------------------ -->
    <template v-if="slug === 'three-parts'">
      <p>{{ t('learn.pages.threeParts.intro') }}</p>
      <ol class="parts">
        <RichText tag="li" :text="t('learn.pages.threeParts.output')" />
        <RichText tag="li" :text="t('learn.pages.threeParts.function')" />
        <RichText tag="li" :text="t('learn.pages.threeParts.input')" />
      </ol>
      <RichText tag="p" :text="t('learn.pages.threeParts.example')" />
      <p class="aside">{{ t('learn.pages.threeParts.aside') }}</p>
    </template>

    <!-- 2 ------------------------------------------------------------------ -->
    <template v-if="slug === 'files-and-modes'">
      <RichText tag="p" :text="t('learn.pages.filesAndModes.file')" />
      <RichText
        tag="p"
        :text="
          t('learn.pages.filesAndModes.modes', {
            modes: limits?.max_modes ?? 16,
            rows: limits?.max_rows_per_mode ?? 128,
          })
        "
      />
      <h2>{{ t('learn.pages.filesAndModes.whyHeading') }}</h2>
      <p>{{ t('learn.pages.filesAndModes.why') }}</p>
      <p>{{ t('learn.pages.filesAndModes.multiply') }}</p>
      <img :src="ps5Photo" :alt="t('learn.pages.filesAndModes.photoAlt')" class="wide" />
      <p class="hint">{{ t('learn.pages.filesAndModes.photoHint') }}</p>
    </template>

    <!-- 3 ------------------------------------------------------------------ -->
    <template v-if="slug === 'changing-mode'">
      <h2>{{ t('learn.pages.changingMode.instantHeading') }}</h2>
      <p>{{ t('learn.pages.changingMode.instant') }}</p>
      <RichText tag="p" :text="t('learn.pages.changingMode.wraps')" />

      <h2>{{ t('learn.pages.changingMode.fileHeading') }}</h2>
      <p>{{ t('learn.pages.changingMode.fileIntro') }}</p>
      <ol class="steps">
        <RichText tag="li" :text="t('learn.pages.changingMode.step1')" />
        <RichText tag="li" :text="t('learn.pages.changingMode.step2')" />
        <RichText tag="li" :text="t('learn.pages.changingMode.step3')" />
      </ol>
      <RichText tag="p" :text="t('learn.pages.changingMode.order')" />
    </template>

    <!-- 4 ------------------------------------------------------------------ -->
    <template v-if="slug === 'lights'">
      <p>{{ t('learn.pages.lights.intro') }}</p>
      <ul class="plain">
        <i18n-t keypath="learn.pages.lights.rule1to5" tag="li" scope="global">
          <template #range><b>{{ t('learn.pages.lights.range1to5') }}</b></template>
          <template #purple><b class="purple">{{ t('learn.pages.lights.purple') }}</b></template>
        </i18n-t>
        <i18n-t keypath="learn.pages.lights.rule6to9" tag="li" scope="global">
          <template #range><b>{{ t('learn.pages.lights.range6to9') }}</b></template>
        </i18n-t>
        <i18n-t keypath="learn.pages.lights.rule10to14" tag="li" scope="global">
          <template #range><b>{{ t('learn.pages.lights.range10to14') }}</b></template>
          <template #blue><b class="blue">{{ t('learn.pages.lights.blue') }}</b></template>
        </i18n-t>
        <i18n-t keypath="learn.pages.lights.rule15and16" tag="li" scope="global">
          <template #range><b>{{ t('learn.pages.lights.range15and16') }}</b></template>
          <template #red><b class="red">{{ t('learn.pages.lights.red') }}</b></template>
        </i18n-t>
      </ul>
      <table class="leds-table">
        <caption>
          {{ t('learn.pages.lights.tableCaption') }}
        </caption>
        <thead>
          <tr>
            <th>{{ t('learn.pages.lights.colMode') }}</th>
            <th>{{ t('learn.pages.lights.colLights') }}</th>
            <th>{{ t('learn.pages.lights.colWords') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in ledRows" :key="r.n">
            <th scope="row">{{ r.n }}</th>
            <td>
              <span class="leds">
                <i v-for="(c, i) in r.lamps" :key="i" :class="[c, { on: c !== 'off' }]" />
              </span>
            </td>
            <td class="words">{{ r.words }}</td>
          </tr>
        </tbody>
      </table>
      <p class="aside">{{ t('learn.pages.lights.aside') }}</p>
    </template>

    <!-- 5 ------------------------------------------------------------------ -->
    <template v-if="slug === 'soft-and-hard'">
      <RichText tag="p" :text="t('learn.pages.softAndHard.intro')" />
      <dl class="pairs">
        <dt class="sip">{{ t('learn.pages.softAndHard.softTerm') }}</dt>
        <RichText tag="dd" :text="t('learn.pages.softAndHard.softDesc')" />
        <dt class="puff">{{ t('learn.pages.softAndHard.hardTerm') }}</dt>
        <RichText tag="dd" :text="t('learn.pages.softAndHard.hardDesc')" />
      </dl>
      <p>{{ t('learn.pages.softAndHard.feedback') }}</p>
      <img :src="frontPhoto" :alt="t('learn.pages.softAndHard.photoAlt')" class="wide" />
      <RichText
        tag="p"
        :text="t('learn.pages.softAndHard.threshold', { page: t('learn.topics.settings.title') })"
      />
      <p class="aside">{{ t('learn.pages.softAndHard.aside') }}</p>
    </template>

    <!-- 6 ------------------------------------------------------------------ -->
    <template v-if="slug === 'functions'">
      <RichText tag="p" :text="t('learn.pages.functions.intro')" />
      <p v-if="reduceMotion" class="hint">{{ t('learn.pages.functions.reducedMotion') }}</p>
      <button v-else class="btn btn--small" type="button" @click="playDemos = !playDemos">
        {{ playDemos ? t('learn.pages.functions.stop') : t('learn.pages.functions.start') }}
      </button>
      <div class="demos">
        <FunctionDemo v-for="d in FUNCTION_DEMOS" :key="d.name" :demo="d" :play="playDemos" />
      </div>
      <RichText tag="p" class="aside" :text="t('learn.pages.functions.aside')" />
    </template>

    <!-- 7 ------------------------------------------------------------------ -->
    <template v-if="slug === 'patterns'">
      <p>{{ t('learn.pages.patterns.intro') }}</p>
      <div class="patterns">
        <section v-for="p in PATTERNS" :key="p.key" class="pattern card">
          <h2>{{ p.title }}</h2>
          <p>{{ p.what }}</p>
          <table v-if="p.rows.length" class="rows">
            <thead>
              <tr>
                <th>{{ t('learn.pages.patterns.colOutput') }}</th>
                <th>{{ t('learn.pages.patterns.colHow') }}</th>
                <th>{{ t('learn.pages.patterns.colWhen') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(r, i) in p.rows" :key="i">
                <td class="mono">{{ r.output }}</td>
                <td class="mono">{{ r.fn }}</td>
                <td class="mono">{{ r.input }}</td>
              </tr>
            </tbody>
          </table>
          <p class="src">{{ t('learn.pages.patterns.from', { source: p.source }) }}</p>
        </section>
      </div>
    </template>

    <!-- 8 ------------------------------------------------------------------ -->
    <template v-if="slug === 'settings'">
      <p>{{ t('learn.pages.settings.intro') }}</p>
      <ol class="precedence">
        <RichText tag="li" :text="t('learn.pages.settings.device')" />
        <RichText tag="li" :text="t('learn.pages.settings.profile')" />
        <RichText tag="li" :text="t('learn.pages.settings.mode')" />
      </ol>
      <p>{{ t('learn.pages.settings.example') }}</p>
      <RichText tag="p" class="aside" :text="t('learn.pages.settings.aside')" />
    </template>

    <!-- 9 ------------------------------------------------------------------ -->
    <template v-if="slug === 'safety'">
      <h2>{{ t('learn.pages.safety.defaultHeading', { file: 'default.csv' }) }}</h2>
      <RichText tag="p" :text="t('learn.pages.safety.defaultWhy')" />
      <RichText tag="p" :text="t('learn.pages.safety.defaultAdvice')" />

      <h2>{{ t('learn.pages.safety.hidingHeading') }}</h2>
      <p>{{ t('learn.pages.safety.hidingIntro') }}</p>
      <p>
        <b>{{ t('learn.pages.safety.dependsOnFirmware') }}</b>
      </p>
      <ul class="plain">
        <RichText
          v-for="(modes, fw) in hiddenModes"
          :key="fw"
          tag="li"
          :text="
            t(
              String(fw) === String(catalog.catalog?.default_firmware)
                ? 'learn.pages.safety.firmwareModesYours'
                : 'learn.pages.safety.firmwareModes',
              { firmware: String(fw), modes: modes.join(', ') },
            )
          "
        />
      </ul>
      <i18n-t keypath="learn.pages.safety.psMode" tag="p" scope="global">
        <template #mode><b>4</b></template>
        <template #name>{{ emulationModes['4'] }}</template>
      </i18n-t>
      <p class="aside">{{ t('learn.pages.safety.aside') }}</p>
      <img :src="rearPhoto" :alt="t('learn.pages.safety.photoAlt')" class="wide" />
    </template>

    <nav class="pager">
      <RouterLink v-if="prev" class="btn" :to="`/learn/${prev.slug}`">{{
        t('learn.common.prev', { title: prev.title })
      }}</RouterLink>
      <span class="spacer" />
      <RouterLink v-if="next" class="btn" :to="`/learn/${next.slug}`">{{
        t('learn.common.next', { title: next.title })
      }}</RouterLink>
    </nav>
  </article>

  <p v-else>
    {{ t('learn.common.notFound') }} <RouterLink to="/learn">{{ t('learn.common.backToList') }}</RouterLink>
  </p>
</template>

<style scoped>
.topic {
  max-width: 46rem;
}
/* RichText writes keywords as <code>; give them the same face as .mono */
.topic :deep(code) {
  font-family: var(--font-mono);
  font-size: 0.95em;
}
.crumb {
  margin: 0 0 var(--sp-2);
  font-size: var(--text-sm);
}
.lede {
  font-size: var(--text-lg);
  color: var(--ink-soft);
}
h2 {
  font-size: var(--text-lg);
  margin-top: var(--sp-5);
}

.aside {
  padding: var(--sp-3);
  border-left: 4px solid var(--line-strong);
  background: var(--paper-sunk);
  border-radius: 0 var(--radius) var(--radius) 0;
  font-size: var(--text-sm);
}

.parts,
.steps,
.precedence {
  padding-left: 1.4rem;
}
.parts li,
.steps li,
.precedence li {
  margin-bottom: var(--sp-2);
}

.plain {
  padding-left: 1.2rem;
}
.plain li {
  margin-bottom: var(--sp-2);
}

.wide {
  display: block;
  width: 100%;
  max-width: 420px;
  height: auto;
  margin: var(--sp-3) 0;
}

.pairs {
  margin: var(--sp-3) 0;
}
.pairs dt {
  font-weight: 700;
  margin-top: var(--sp-2);
}
.pairs dt.sip {
  color: var(--sip);
}
.pairs dt.puff {
  color: var(--puff);
}
.pairs dd {
  margin: 0 0 var(--sp-2);
}

.leds-table {
  border-collapse: collapse;
  margin: var(--sp-3) 0;
}
.leds-table caption {
  text-align: left;
  font-size: var(--text-xs);
  color: var(--ink-soft);
  padding-bottom: var(--sp-1);
}
.leds-table th,
.leds-table td {
  border: 1px solid var(--line);
  padding: 3px var(--sp-2);
  text-align: left;
  font-size: var(--text-sm);
}
.leds {
  display: inline-flex;
  gap: 3px;
}
.leds i {
  width: 11px;
  height: 11px;
  border-radius: 50%;
  border: 1px solid var(--ink-soft);
  background: #fff;
}
.leds i.on {
  background: var(--led);
  border-color: var(--led);
}
.leds i.purple,
b.purple {
  --led: var(--led-purple);
  color: var(--led-purple);
}
.leds i.blue,
b.blue {
  --led: var(--led-blue);
  color: var(--led-blue);
}
.leds i.red,
b.red {
  --led: var(--led-red);
  color: var(--led-red);
}
.words {
  font-size: var(--text-xs);
  color: var(--ink-soft);
}

.demos {
  display: grid;
  gap: var(--sp-3);
  margin: var(--sp-3) 0;
}

.patterns {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
  margin: var(--sp-3) 0;
}
.pattern {
  padding: var(--sp-4);
}
.pattern h2 {
  margin-top: 0;
  font-size: var(--text-base);
}
.rows {
  border-collapse: collapse;
  margin: var(--sp-2) 0;
  width: 100%;
}
.rows th,
.rows td {
  border: 1px solid var(--line);
  padding: 3px var(--sp-2);
  text-align: left;
  font-size: var(--text-sm);
}
.rows thead th {
  background: var(--paper-sunk);
  font-size: var(--text-xs);
}
.src {
  margin: 0;
  font-size: var(--text-xs);
  color: var(--ink-faint);
}

.pager {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  margin-top: var(--sp-6);
  padding-top: var(--sp-4);
  border-top: 1px solid var(--line);
}
</style>
