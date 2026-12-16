<script setup lang="ts">
/**
 * Edits one PS5 button from the controller's side: "Circle is pressed when you
 * [input]". It writes the same rows the device view does — a row is an output and
 * the input that fires it — only grouped by output instead of by input.
 *
 * Every field is a catalog list, never free text, apart from the game action and
 * the note, which never reach the device. Sequence rows (more than one input) are
 * shown read-only, as in the device view.
 */
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import FunctionPicker from './FunctionPicker.vue'
import type { PadKind, PadPart } from '@/device/pad'
import { inputKindTitle } from '@/device/pad'
import type { EditMapping } from '@/stores/document'
import { useCatalogStore } from '@/stores/catalog'
import { useDocumentStore } from '@/stores/document'

const props = defineProps<{ part: PadPart; kind: PadKind }>()

const { t } = useI18n()
const catalog = useCatalogStore()
const docStore = useDocumentStore()

const modeKey = computed(() => docStore.selectedMode?.key ?? null)
const modeName = computed(() => docStore.selectedMode?.name)
/**
 * The drawing and the profile can use different names: an Xbox drawing over a
 * PlayStation-named profile, say. The button is the same output either way; the
 * grey keyword is what the file will call it.
 */
const namesDiffer = computed(() => {
  const fileXbox = docStore.doc?.console === 'xbox'
  return fileXbox !== (props.kind === 'xbox')
})
const fileNames = computed(() => (docStore.doc?.console === 'xbox' ? 'Xbox' : 'PlayStation'))

const expandedKey = ref<string | null>(null)

/**
 * The D-pad diagonals and the touchpad swipes are folded away until asked for.
 * One already in use always shows, so nothing mapped is ever hidden.
 */
const showExtra = ref(false)
watch(
  () => props.part.key,
  () => {
    showExtra.value = false
    expandedKey.value = null
  },
)

/**
 * Rows added from this panel. One stays on screen while its input is still blank;
 * a blank row that was already in the file is only counted (see `emptyCount`), or
 * an imported profile's spare rows would fill the D-pad with empty pickers.
 */
const addedHere = ref(new Set<string>())

function rowsFor(output: string) {
  return docStore
    .mappingsForOutput(output)
    .filter((r) => r.inputs.length > 0 || addedHere.value.has(r.key))
}

function emptyCount(output: string) {
  return docStore.mappingsForOutput(output).length - rowsFor(output).length
}

function used(output: string) {
  return rowsFor(output).length > 0
}

const shownOutputs = computed(() =>
  props.part.outputs.filter(
    (o) => showExtra.value || !props.part.extra?.includes(o.name) || used(o.name),
  ),
)
const hiddenCount = computed(() => props.part.outputs.length - shownOutputs.value.length)

/** Inputs grouped for the picker: current names only, under the profile's own names. */
const inputGroups = computed(() => {
  const groups = new Map<string, { name: string; label: string }[]>()
  for (const i of catalog.currentInputs) {
    const title = inputKindTitle(i.kind)
    if (!groups.has(title)) groups.set(title, [])
    groups.get(title)!.push({ name: i.name, label: docStore.inputName(i.name, i.label ?? i.name) })
  }
  return [...groups.entries()].map(([title, items]) => ({ title, items }))
})

const knownInputs = computed(() => new Set(catalog.currentInputs.map((i) => i.name)))
/** An input the catalog does not offer (an older name) still shows as the row's value. */
function unknownInput(row: EditMapping) {
  const i = row.inputs[0]
  return i && !knownInputs.value.has(i) ? i : null
}

function inputWords(inputs: string[]) {
  return inputs.map((i) => docStore.inputName(i, catalog.inputLabel(i))).join(t('findingJoin.then'))
}

function fnText(row: EditMapping) {
  const fn = row.function || 'normal'
  return fn === 'normal' && !row.params.length
    ? ''
    : `${fn}${row.params.length ? ' ' + row.params.join(' ') : ''}`
}

/** Adds a row for this output and puts focus on its input picker, the next step. */
async function add(output: string) {
  if (!modeKey.value) return
  const row = docStore.addMapping(modeKey.value, { output, inputs: [] })
  if (!row) return
  addedHere.value.add(row.key)
  await nextTick()
  document.getElementById(`pad-in-${row.key}`)?.focus()
}

function setInput(row: EditMapping, input: string) {
  if (!modeKey.value) return
  docStore.updateMapping(modeKey.value, row.key, { inputs: input ? [input] : [] })
}

function update(row: EditMapping, patch: Partial<EditMapping>) {
  if (!modeKey.value) return
  docStore.updateMapping(modeKey.value, row.key, patch)
}

function remove(row: EditMapping) {
  if (!modeKey.value) return
  docStore.deleteMapping(modeKey.value, row.key)
}

function actionFor(output: string) {
  return docStore.actionFor(output, modeName.value) ?? ''
}

function setAction(output: string, value: string) {
  docStore.setAction(output, value, modeName.value ?? null)
}

const heading = computed(() =>
  props.part.glyph ? `${props.part.name} ${props.part.glyph}` : props.part.name,
)

/** One heading per output only where the part has several (the D-pad, a stick). */
const several = computed(() => props.part.outputs.length > 1)
</script>

<template>
  <div class="editor">
    <header>
      <h3>{{ heading }}</h3>
    </header>
    <p v-if="namesDiffer" class="hint">
      {{ t('pad.editor.otherNames', { console: fileNames }) }}
    </p>

    <section v-for="o in shownOutputs" :key="o.name" class="output">
      <h4 v-if="several">
        {{ o.label }} <code class="mono">{{ catalog.outputLabel(o.name, docStore.doc?.console) }}</code>
      </h4>
      <p v-else class="keyword">
        <code class="mono">{{ catalog.outputLabel(o.name, docStore.doc?.console) }}</code>
      </p>

      <div class="field">
        <label :for="`pad-act-${o.name}`">{{ t('pad.editor.gameAction') }}</label>
        <input
          :id="`pad-act-${o.name}`"
          class="input"
          type="text"
          :value="actionFor(o.name)"
          :placeholder="t('pad.editor.gameActionPlaceholder')"
          @input="setAction(o.name, ($event.target as HTMLInputElement).value)"
        />
      </div>

      <p v-if="!rowsFor(o.name).length" class="hint">
        {{ t('pad.editor.nothingPresses') }}
      </p>

      <ul class="rows">
        <li v-for="row in rowsFor(o.name)" :key="row.key" class="row-card">
          <template v-if="row.inputs.length > 1">
            <i18n-t keypath="pad.editor.sequence" tag="p" class="sentence" scope="global">
              <template #inputs><b>{{ inputWords(row.inputs) }}</b></template>
            </i18n-t>
            <p class="hint">
              {{ t('pad.editor.sequenceHint') }}
            </p>
          </template>

          <template v-else>
            <!-- One sentence with the picker inside it, so a language can put the
                 picker where its word order wants it. The picker's name is the
                 words before it in English. -->
            <i18n-t
              :keypath="fnText(row) ? 'pad.editor.pressedWhenAs' : 'pad.editor.pressedWhen'"
              tag="p"
              class="sentence"
              scope="global"
            >
              <template #input>
                <select
                  :id="`pad-in-${row.key}`"
                  class="inline"
                  :aria-label="t('pad.editor.inputPicker')"
                  :value="row.inputs[0] ?? ''"
                  @change="setInput(row, ($event.target as HTMLSelectElement).value)"
                >
                  <option value="" disabled>{{ t('pad.editor.choose') }}</option>
                  <option v-if="unknownInput(row)" :value="unknownInput(row)!">
                    {{ t('pad.editor.currentInput', { input: unknownInput(row) }) }}
                  </option>
                  <optgroup v-for="g in inputGroups" :key="g.title" :label="g.title">
                    <option v-for="i in g.items" :key="i.name" :value="i.name">{{ i.label }}</option>
                  </optgroup>
                </select>
              </template>
              <template #function><b>{{ fnText(row) }}</b></template>
            </i18n-t>

            <div class="row-actions">
              <button
                class="btn btn--small btn--quiet"
                type="button"
                :aria-expanded="expandedKey === row.key"
                @click="expandedKey = expandedKey === row.key ? null : row.key"
              >
                {{ expandedKey === row.key ? t('pad.editor.hideDetails') : t('pad.editor.details') }}
              </button>
              <button class="btn btn--small btn--danger" type="button" @click="remove(row)">
                {{ t('pad.editor.remove') }}
              </button>
            </div>

            <div v-if="expandedKey === row.key" class="details">
              <FunctionPicker
                :fn="row.function"
                :params="row.params"
                @update="(fn, params) => update(row, { function: fn, params })"
              />
              <div class="field">
                <label :for="`pad-c-${row.key}`">{{ t('pad.editor.note') }}</label>
                <input
                  :id="`pad-c-${row.key}`"
                  class="input"
                  type="text"
                  :value="row.comment ?? ''"
                  @input="update(row, { comment: ($event.target as HTMLInputElement).value || null })"
                />
                <p class="hint">{{ t('pad.editor.noteHint') }}</p>
              </div>
            </div>
          </template>
        </li>
      </ul>

      <p v-if="emptyCount(o.name)" class="hint">
        {{ t('pad.editor.emptyRows', { n: emptyCount(o.name) }, emptyCount(o.name)) }}
      </p>

      <button class="btn btn--small add" type="button" @click="add(o.name)">
        {{ rowsFor(o.name).length ? t('pad.editor.addAnother') : t('pad.editor.addFirst') }}
      </button>
    </section>

    <button
      v-if="hiddenCount > 0"
      class="btn btn--small btn--quiet add"
      type="button"
      @click="showExtra = true"
    >
      {{ t('pad.editor.showMore', { n: hiddenCount }, hiddenCount) }}
    </button>
  </div>
</template>

<style scoped>
.editor {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
}
header h3 {
  margin: 0;
  font-size: var(--text-lg);
}

.output {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  padding-top: var(--sp-3);
  border-top: 1px solid var(--line);
}
.output h4 {
  margin: 0;
  font-size: var(--text-base);
}
.output code,
.keyword code {
  color: var(--ink-faint);
  font-size: var(--text-xs);
  font-weight: 400;
}
.keyword {
  margin: 0;
}
.add {
  align-self: flex-start;
}

.rows {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
}
.row-card {
  border: 1px solid var(--line);
  border-radius: var(--radius);
  padding: var(--sp-3);
  background: var(--paper);
}
.sentence {
  margin: 0;
  line-height: 1.8;
}
select.inline {
  min-height: var(--target);
  max-width: 100%;
  padding: 0 var(--sp-2);
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-sm);
  background: var(--paper);
}
.row-actions {
  display: flex;
  gap: var(--sp-2);
  margin-top: var(--sp-2);
}
.details {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
  margin-top: var(--sp-3);
  padding-top: var(--sp-3);
  border-top: 1px solid var(--line);
}
</style>
