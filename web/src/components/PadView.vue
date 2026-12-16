<script setup lang="ts">
/**
 * A game controller (PS5 or Xbox), the other way round from the device view: start from the
 * button the game wants pressed, and see (or choose) what on the QuadStick presses
 * it. Clicking a button on the drawing, or its entry in the list under it, picks
 * it; the editor beside the pane then edits that button's rows.
 *
 * The list is the keyboard path. The spots on the drawing are a shortcut for the
 * pointer and are kept out of the tab order, so a keyboard user does not tab
 * through every button twice.
 */
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { PAD_GROUPS } from '@/device/pad'
import type { PadGroup, PadLayout, PadPart } from '@/device/pad'
import { useCatalogStore } from '@/stores/catalog'
import { useDocumentStore } from '@/stores/document'

const props = defineProps<{ layout: PadLayout; selected: string | null }>()
const emit = defineEmits<{ select: [key: string] }>()

const { t } = useI18n()
const catalog = useCatalogStore()
const docStore = useDocumentStore()

/** The part being pointed at, in the list or on the drawing: both light together. */
const hovered = ref<string | null>(null)
/** The one spot under the pointer, which alone shows the tooltip. */
const tipAt = ref<string | null>(null)

function enterSpot(part: string, id: string) {
  hovered.value = part
  tipAt.value = id
}
function leaveSpot() {
  hovered.value = null
  tipAt.value = null
}

function partsIn(group: PadGroup) {
  return props.layout.parts.filter((p) => p.group === group)
}

function inputWords(inputs: string[]) {
  return inputs.map((i) => docStore.inputName(i, catalog.inputLabel(i))).join(t('findingJoin.then'))
}

/**
 * What presses this part in the selected mode, one short phrase per row: the input
 * alone for a one-output button, "Up: Left sip" for the D-pad and the sticks.
 */
function pressedBy(p: PadPart): string[] {
  const words: string[] = []
  for (const o of p.outputs) {
    for (const row of docStore.mappingsForOutput(o.name)) {
      if (!row.inputs.length) continue
      const how = inputWords(row.inputs)
      words.push(p.outputs.length > 1 ? t('pad.view.outputPressedBy', { output: o.label, inputs: how }) : how)
    }
  }
  return words
}

const summaries = computed(() => {
  const m: Record<string, string[]> = {}
  for (const p of props.layout.parts) m[p.key] = pressedBy(p)
  return m
})

function summary(p: PadPart) {
  const w = summaries.value[p.key] ?? []
  if (!w.length) return t('pad.view.nothingPresses')
  if (w.length <= 2) return w.join(' · ')
  return t('pad.view.summaryMore', { list: w.slice(0, 2).join(' · '), n: w.length - 2 })
}

function title(p: PadPart) {
  return p.glyph ? `${p.name} ${p.glyph}` : p.name
}
</script>

<template>
  <div class="pad-view">
    <figure class="shot">
      <!-- The spots are placed against this box, which holds the drawing alone: on
           the figure, the caption's height would stretch every top % downward. -->
      <div class="stage">
      <img :src="layout.image" :alt="layout.alt" />
      <template v-for="p in layout.parts" :key="p.key">
        <button
          v-for="(s, i) in p.spots"
          :key="`${p.key}-${i}`"
          type="button"
          class="spot"
          :class="{ on: selected === p.key, lit: hovered === p.key }"
          :style="{ left: `${s.x}%`, top: `${s.y}%`, '--r': `${s.r}%` }"
          tabindex="-1"
          aria-hidden="true"
          :data-part="p.key"
          @click="emit('select', p.key)"
          @mouseenter="enterSpot(p.key, `${p.key}-${i}`)"
          @mouseleave="leaveSpot"
        >
          <span v-if="tipAt === `${p.key}-${i}`" class="tip">
            <b>{{ title(p) }}</b>
            <i>{{ summary(p) }}</i>
          </span>
        </button>
      </template>
      </div>
      <figcaption>
        {{ t('pad.view.caption') }}
      </figcaption>
    </figure>

    <div class="groups">
      <section v-for="g in PAD_GROUPS" :key="g.key" class="group">
        <h3>{{ g.title }}</h3>
        <ul>
          <li v-for="p in partsIn(g.key)" :key="p.key">
            <button
              type="button"
              class="entry"
              :class="{
                on: selected === p.key,
                lit: hovered === p.key,
                free: !(summaries[p.key] ?? []).length,
              }"
              :aria-pressed="selected === p.key"
              :data-part="p.key"
              @click="emit('select', p.key)"
              @mouseenter="hovered = p.key"
              @mouseleave="hovered = null"
              @focus="hovered = p.key"
              @blur="hovered = null"
            >
              <b>{{ title(p) }}</b>
              <span>{{ summary(p) }}</span>
            </button>
          </li>
        </ul>
      </section>
    </div>
  </div>
</template>

<style scoped>
.pad-view {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
}

.shot {
  position: relative;
  margin: 0 auto;
  width: 100%;
  max-width: 880px;
}
.stage {
  position: relative;
}
.shot img {
  display: block;
  width: 100%;
  height: auto;
}
.shot figcaption {
  margin-top: var(--sp-2);
  font-size: var(--text-sm);
  color: var(--ink-soft);
  text-align: center;
}

/* Sized from the image width and kept round, as on the device photo. */
.spot {
  position: absolute;
  width: calc(var(--r) * 2);
  aspect-ratio: 1;
  transform: translate(-50%, -50%);
  border-radius: 50%;
  border: 2px solid transparent;
  background: transparent;
  padding: 0;
  cursor: pointer;
  z-index: 2;
  transition:
    background-color 120ms ease,
    border-color 120ms ease;
}
.spot:hover,
.spot.lit {
  background: color-mix(in srgb, var(--callout) 38%, transparent);
  border-color: color-mix(in srgb, var(--callout-edge) 70%, transparent);
}
.spot.on {
  background: color-mix(in srgb, var(--callout) 30%, transparent);
  border-color: var(--callout-edge);
  box-shadow: 0 0 0 2px #fff;
}

.tip {
  position: absolute;
  top: calc(100% + 6px);
  left: 50%;
  transform: translateX(-50%);
  z-index: 3;
  display: flex;
  flex-direction: column;
  gap: 2px;
  width: max-content;
  max-width: 15rem;
  padding: var(--sp-2);
  border-radius: var(--radius);
  border: 1px solid var(--line-strong);
  background: var(--paper);
  box-shadow: 0 2px 10px rgb(0 0 0 / 25%);
  text-align: left;
  line-height: 1.35;
  pointer-events: none;
}
.tip b {
  font-size: var(--text-sm);
  color: var(--ink);
}
.tip i {
  font-style: normal;
  font-size: var(--text-xs);
  color: var(--ink-soft);
}

/* --- the list ------------------------------------------------------------- */
.groups {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
  gap: var(--sp-3) var(--sp-4);
}
.group h3 {
  margin: 0 0 var(--sp-2);
  font-size: var(--text-sm);
  color: var(--ink-soft);
}
.group ul {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
}
.entry {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 1px;
  width: 100%;
  min-height: var(--target);
  padding: var(--sp-1) var(--sp-3);
  border: 1px solid var(--line-strong);
  border-radius: var(--radius);
  background: var(--paper);
  text-align: left;
  font: inherit;
  cursor: pointer;
}
.entry b {
  font-size: var(--text-sm);
}
.entry span {
  font-size: var(--text-xs);
  color: var(--ink-soft);
}
/* A button nothing presses yet is visibly free, like an empty slot on the device. */
.entry.free {
  border-style: dashed;
  background: var(--paper-sunk);
}
.entry:hover,
.entry.lit {
  border-color: var(--callout-edge);
}
.entry.on {
  border-color: var(--mode);
  background: var(--mode-soft);
  box-shadow: inset 4px 0 0 var(--mode);
}
.entry:focus-visible {
  outline: var(--focus);
  outline-offset: var(--focus-offset);
}
</style>
