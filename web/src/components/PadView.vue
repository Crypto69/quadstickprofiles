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
 *
 * What each button does in the game is written beside its label on the drawing, and
 * under its name in the list. It comes from the profile's own game actions for the
 * selected mode, or, with a game list picked, from that game's chosen game mode
 * ("On foot", "Vehicle"…). Picking a game mode the profile has a QuadStick mode for
 * selects that mode; one it has not is shown as a preview, and one button makes a
 * QuadStick mode for every game mode the profile lacks.
 */
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { PAD_GROUPS } from '@/device/pad'
import type { PadGroup, PadLayout, PadPart, PadTag } from '@/device/pad'
import { describe } from '@/api/errors'
import GamePicker from '@/components/GamePicker.vue'
import type { Coded } from '@/api/types'
import { useFilePicker } from '@/composables/useFilePicker'
import { findingText } from '@/i18n/findings'
import { useCatalogStore } from '@/stores/catalog'
import { useDocumentStore } from '@/stores/document'
import { gameAction, useGamesStore } from '@/stores/games'

const props = defineProps<{ layout: PadLayout; selected: string | null }>()
const emit = defineEmits<{ select: [key: string] }>()

const { t } = useI18n()
const catalog = useCatalogStore()
const docStore = useDocumentStore()
const games = useGamesStore()
games.load()

/* --- the game list and its game mode -------------------------------------- */
/** The picked game list's name; '' for the profile's own labels. */
const gameName = ref('')
const gameModeName = ref('')
const game = computed(() => games.find(gameName.value))
const gameMode = computed(
  () => game.value?.modes.find((m) => m.name === gameModeName.value) ?? game.value?.modes[0] ?? null,
)
const modeName = computed(() => docStore.selectedMode?.name ?? null)
const sameName = (a: string | null | undefined, b: string | null | undefined) =>
  !!a && !!b && a.toLocaleLowerCase() === b.toLocaleLowerCase()

/** The game mode is the selected QuadStick mode, so the profile's own labels show. */
const onThisMode = computed(() => !game.value || sameName(gameMode.value?.name, modeName.value))

// A profile made for a game opens on that game's list, once the names are in.
watch(
  () => [docStore.id, games.loaded] as const,
  () => {
    gameName.value = games.summary(docStore.doc?.game, docStore.doc?.console)?.game ?? ''
  },
  { immediate: true },
)
// A picked game's whole list is fetched when it is picked, and kept.
watch(
  gameName,
  (name) => {
    if (name) games.open(name)
  },
  { immediate: true },
)
// Selecting a QuadStick mode named like a game mode shows that game mode.
watch(
  [modeName, game],
  () => {
    const match = game.value?.modes.find((m) => sameName(m.name, modeName.value))
    if (match) gameModeName.value = match.name
    else if (!game.value?.modes.some((m) => m.name === gameModeName.value)) {
      gameModeName.value = game.value?.modes[0]?.name ?? ''
    }
  },
  { immediate: true },
)

/** Picking a game mode selects the QuadStick mode of that name, when there is one. */
function pickGameMode(name: string) {
  gameModeName.value = name
  const m = docStore.doc?.modes.find((x) => sameName(x.name, name))
  if (m) docStore.selectMode(m.key)
}

/** What a button does: the profile's label in its own mode, else the game list's. */
function shownAction(output: string): string | null {
  const own = docStore.actionFor(output, modeName.value ?? undefined)
  if (!game.value) return own
  const listed = gameAction(game.value, gameMode.value, output)
  return onThisMode.value ? (own ?? listed) : listed
}

/** A label without its last bracket: "Crouch (hold: Rest)" -> "Crouch". */
function brief(label: string) {
  const short = label.replace(/\s*\([^()]*\)\s*$/, '')
  return short || label
}

/** A part's game action in full (the list, the tooltip) and in brief (the drawing). */
function actionsBy(say: (a: string) => string) {
  const m: Record<string, string> = {}
  for (const p of props.layout.parts) {
    const words: string[] = []
    for (const o of p.outputs) {
      const a = shownAction(o.name)
      if (a && !words.includes(say(a))) words.push(say(a))
    }
    if (words.length) m[p.key] = words.join(' / ')
  }
  return m
}
const actions = computed(() => actionsBy((a) => a))
/**
 * The drawing has room for one short line beside each label, so it says the main
 * action only; what a hold or a double press does is in the list and the tooltip.
 */
const briefActions = computed(() => actionsBy(brief))

function tagStyle(tag: PadTag) {
  const dx = { start: '0', end: '-100%', center: '-50%' }[tag.align]
  const dy = { above: '-100%', below: '0', middle: '-50%' }[tag.v]
  return { left: `${tag.x}%`, top: `${tag.y}%`, transform: `translate(${dx}, ${dy})` }
}

/* --- making QuadStick modes, importing and removing lists ------------------ */
const maxModes = computed(() => catalog.catalog?.limits.max_modes ?? 16)
const missing = computed(() =>
  (game.value?.modes ?? []).filter((m) => !docStore.doc?.modes.some((x) => sameName(x.name, m.name))),
)
const notice = ref('')
const problem = ref('')
const leftOut = ref<Coded[]>([])
const confirmRemove = ref(false)

function makeModes() {
  if (!game.value) return
  const { added, noRoom } = docStore.addGameModes(game.value, maxModes.value)
  const parts = []
  if (added.length) parts.push(t('pad.games.added', { names: added.join(', '), n: added.length }, added.length))
  if (noRoom.length) parts.push(t('pad.games.noRoom', { names: noRoom.join(', '), max: maxModes.value }))
  notice.value = parts.join(' ')
  problem.value = ''
}

const { fileInput, pickFile, onFileChosen } = useFilePicker(async (file) => {
  notice.value = ''
  problem.value = ''
  leftOut.value = []
  try {
    const r = await games.importFile(file)
    gameName.value = r.game.game
    const n = r.game.modes.length
    notice.value = t(r.replaced ? 'pad.games.replaced' : 'pad.games.imported', { game: r.game.game, n }, n)
    leftOut.value = r.warnings
  } catch (e) {
    problem.value = describe(e)
  }
})

async function removeGame() {
  const name = game.value?.game
  confirmRemove.value = false
  if (!name) return
  try {
    await games.remove(name)
    gameName.value = ''
    notice.value = t('pad.games.removed', { game: name })
    problem.value = ''
  } catch (e) {
    problem.value = describe(e)
  }
}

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

/** The tooltip and the list say what the button does before what presses it. */
function act(p: PadPart) {
  return actions.value[p.key] ?? ''
}

function title(p: PadPart) {
  return p.glyph ? `${p.name} ${p.glyph}` : p.name
}
</script>

<template>
  <div class="pad-view">
    <div class="game-bar">
      <GamePicker v-model="gameName" :names="games.names" />
      <label v-if="game && game.modes.length" class="pick">
        <span>{{ t('pad.games.gameMode') }}</span>
        <select
          :value="gameMode?.name ?? ''"
          data-test="game-mode"
          @change="pickGameMode(($event.target as HTMLSelectElement).value)"
        >
          <option v-for="m in game.modes" :key="m.name" :value="m.name">{{ m.name }}</option>
        </select>
      </label>
      <button v-if="missing.length" type="button" class="btn" data-test="make-modes" @click="makeModes">
        {{ t('pad.games.addModes', { n: missing.length }, missing.length) }}
      </button>
      <button type="button" class="btn" data-test="import-game" @click="pickFile">
        {{ t('pad.games.import') }}
      </button>
      <input
        ref="fileInput"
        class="hidden-file"
        type="file"
        accept=".md,.markdown,.txt"
        :aria-label="t('pad.games.import')"
        @change="onFileChosen"
      />
      <template v-if="game">
        <button v-if="!confirmRemove" type="button" class="btn btn--quiet" @click="confirmRemove = true">
          {{ t('pad.games.remove') }}
        </button>
        <span v-else class="confirm" role="group" :aria-label="t('pad.games.remove')">
          {{ t('pad.games.removeConfirm', { game: game.game }) }}
          <button type="button" class="btn btn--danger" data-test="remove-yes" @click="removeGame">
            {{ t('pad.games.removeYes') }}
          </button>
          <button type="button" class="btn" @click="confirmRemove = false">{{ t('pad.games.keep') }}</button>
        </span>
      </template>
    </div>
    <p v-if="game && missing.length" class="hint">{{ t('pad.games.addModesHint') }}</p>
    <p v-if="game && gameMode && !onThisMode" class="hint preview" data-test="preview">
      {{ t('pad.games.preview', { mode: gameMode.name, game: game.game }) }}
    </p>
    <p v-if="notice" class="hint notice" role="status">{{ notice }}</p>
    <p v-if="problem" class="error" role="alert">{{ problem }}</p>
    <div v-if="leftOut.length" class="left-out">
      <p class="hint">{{ t('pad.games.leftOut') }}</p>
      <ul>
        <li v-for="(w, i) in leftOut" :key="i">{{ findingText(w) }}</li>
      </ul>
    </div>
    <p class="hint">{{ t('pad.games.importHint') }}</p>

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
            <em v-if="act(p)">{{ act(p) }}</em>
            <i>{{ summary(p) }}</i>
          </span>
        </button>
      </template>
      <!-- What each button does in the game, beside its label. The list under the
           drawing says the same, so these are kept from screen readers. -->
      <template v-for="p in layout.parts" :key="`tag-${p.key}`">
        <span
          v-if="p.tag && briefActions[p.key]"
          class="tag"
          :class="[p.tag.align, { lit: hovered === p.key, on: selected === p.key }]"
          :style="tagStyle(p.tag)"
          :data-tag="p.key"
          aria-hidden="true"
          >{{ p.tag.prefix ? `${p.tag.prefix} ` : '' }}{{ briefActions[p.key] }}</span
        >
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
              <em v-if="act(p)" class="act">{{ act(p) }}</em>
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
  /* the action text is sized from the drawing's width, so it keeps its place */
  container-type: inline-size;
}

/* --- the game bar ----------------------------------------------------------- */
.game-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: var(--sp-2) var(--sp-3);
}
.pick {
  display: flex;
  flex-direction: column;
  gap: 2px;
  font-size: var(--text-sm);
  color: var(--ink-soft);
}
.pick select {
  min-height: var(--target);
  min-width: 12rem;
  font: inherit;
  color: var(--ink);
}
.hidden-file {
  display: none;
}
.confirm {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-2);
  font-size: var(--text-sm);
}
.pad-view > .hint,
.pad-view > .error {
  margin: 0;
}
.error {
  color: var(--error);
  font-size: var(--text-sm);
}
.left-out ul {
  margin: var(--sp-1) 0 0;
  padding-left: var(--sp-4);
  font-size: var(--text-sm);
}

/* --- the game action beside each label --------------------------------------- */
.tag {
  position: absolute;
  z-index: 1;
  width: max-content;
  max-width: 20%;
  padding: 0 0.3em;
  border-radius: 3px;
  background: color-mix(in srgb, var(--paper) 88%, transparent);
  color: var(--ink);
  font-size: clamp(8px, 1.4cqw, 13px);
  font-weight: 600;
  line-height: 1.2;
  /* one line each, so neighbours never run into each other; the list has it all */
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  pointer-events: none;
}
.tag.start {
  text-align: left;
}
.tag.end {
  text-align: right;
}
.tag.center {
  max-width: 12%;
  text-align: center;
}
.tag.lit,
.tag.on {
  outline: 2px solid var(--callout-edge);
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
.tip em {
  font-style: normal;
  font-size: var(--text-xs);
  font-weight: 600;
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
.entry .act {
  font-style: normal;
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--ink);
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
