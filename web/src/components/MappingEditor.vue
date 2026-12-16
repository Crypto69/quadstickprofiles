<script setup lang="ts">
/**
 * Edits everything mapped to one input, as sentences:
 * "Press [output] when you [input] as [function]".
 *
 * Every keyword field is a constrained list from the catalog — never free text,
 * so the editor cannot produce a name the QuadStick would reject. Sequence and
 * per-mode preference rows are shown read-only: the file format allows both, but
 * neither is verified on a device yet (see docs/file-format.md).
 */
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import FunctionPicker from './FunctionPicker.vue'
import type { EditMapping } from '@/stores/document'
import { useCatalogStore } from '@/stores/catalog'
import { useDocumentStore } from '@/stores/document'

const props = defineProps<{ input: string }>()

const { t } = useI18n()

const catalog = useCatalogStore()
const docStore = useDocumentStore()

const expandedKey = ref<string | null>(null)

const label = computed(() => docStore.inputName(props.input, catalog.inputLabel(props.input)))
const consoleName = computed(() => docStore.doc?.console ?? 'playstation')
const modeKey = computed(() => docStore.selectedMode?.key ?? null)
const modeName = computed(() => docStore.selectedMode?.name)

const mappings = computed(() => docStore.mappingsForInput(props.input))

/** Outputs grouped for the picker, under the profile's naming set — the store's one shape. */
const outputGroups = computed(() => catalog.outputGroups(consoleName.value))

/**
 * An output the catalog does not list is still the row's real value: it goes in as
 * the first option, marked "(current)", so it is visible and is not silently
 * replaced by whatever the browser shows first.
 */
const knownOutputs = computed(
  () => new Set((catalog.catalog?.outputs ?? []).map((o) => o.name)),
)
function unknownOutput(row: EditMapping) {
  return row.output && !knownOutputs.value.has(row.output) ? row.output : null
}

/** Output groups the page names in words; any other group id shows as it is. */
const GROUPS = new Set(['button', 'dpad', 'stick', 'system', 'keyboard', 'ir', 'other', 'unknown'])
function groupLabel(grp: string) {
  return GROUPS.has(grp) ? t(`rows.shared.outputGroup.${grp}`) : grp
}

/** An option: the output as this console names it, and its description when that differs. */
function optionText(o: { name: string; shown: string; label: string }) {
  return o.label !== o.name ? t('rows.mappingEditor.outputOption', { shown: o.shown, label: o.label }) : o.shown
}

function add() {
  if (!modeKey.value) return
  const row = docStore.addMapping(modeKey.value, { inputs: [props.input], output: '' })
  if (row) expandedKey.value = row.key
}

function update(row: EditMapping, patch: Partial<EditMapping>) {
  if (!modeKey.value) return
  docStore.updateMapping(modeKey.value, row.key, patch)
}

function remove(row: EditMapping) {
  if (!modeKey.value) return
  docStore.deleteMapping(modeKey.value, row.key)
}

/** A row with more than one input fires last in a sequence; we don't edit those yet. */
function isSequence(row: EditMapping) {
  return row.kind === 'mapping' && row.inputs.length > 1
}

function sequenceText(row: EditMapping) {
  return row.inputs
    .map((i) => docStore.inputName(i, catalog.inputLabel(i)))
    .reduce((before, after) => t('rows.shared.then', { before, after }))
}

/** The function and its parameters as the device reads them, or null for plain `normal`. */
function fnText(row: EditMapping) {
  const fn = row.function || 'normal' // an empty cell reads as normal on the device
  if (fn === 'normal' && !row.params.length) return null
  return `${fn}${row.params.length ? ' ' + row.params.join(' ') : ''}`
}

function actionFor(row: EditMapping) {
  return docStore.actionFor(row.output, modeName.value) ?? ''
}

/** The mapping as one readable sentence, for assistive technology. */
function sentenceFor(row: EditMapping) {
  const output = row.output
    ? catalog.outputLabel(row.output, consoleName.value)
    : t('rows.mappingEditor.nothingOutput')
  const fn = fnText(row)
  return fn
    ? t('rows.mappingEditor.sentenceAs', { output, input: label.value, function: fn })
    : t('rows.mappingEditor.sentence', { output, input: label.value })
}

function setAction(row: EditMapping, value: string) {
  docStore.setAction(row.output, value, modeName.value ?? null)
}
</script>

<template>
  <div class="editor">
    <header>
      <h3>{{ label }}</h3>
      <code class="mono">{{ input }}</code>
      <span v-if="catalog.isLegacyInput(input)" class="badge badge--warning">{{ t('rows.mappingEditor.olderName') }}</span>
    </header>

    <p v-if="!mappings.length" class="hint">
      {{ t('rows.mappingEditor.nothingYet') }}
    </p>

    <ul class="rows">
      <li v-for="row in mappings" :key="row.key" class="row-card">
        <!-- a sequence row: read-only until one is verified on a device -->
        <template v-if="isSequence(row)">
          <i18n-t keypath="rows.mappingEditor.sequenceSentence" tag="p" class="sentence" scope="global">
            <template #output><b>{{ catalog.outputLabel(row.output, consoleName) }}</b></template>
            <template #inputs><b>{{ sequenceText(row) }}</b></template>
          </i18n-t>
          <p class="hint">{{ t('rows.mappingEditor.sequenceHint') }}</p>
        </template>

        <!-- an ordinary mapping -->
        <template v-else>
          <!-- A screen reader gets the mapping as one plain sentence, which also
               describes the control: the select is named by its own sr-only label and
               stays in the accessibility tree — nothing focusable is ever hidden. -->
          <p class="sentence">
            <span :id="`sent-${row.key}`" class="sr-only">{{ sentenceFor(row) }}</span>
            <i18n-t :keypath="fnText(row) ? 'rows.mappingEditor.sentenceAs' : 'rows.mappingEditor.sentence'" tag="span" scope="global">
              <template #output><select
                :id="`out-${row.key}`"
                class="inline"
                :value="row.output"
                :aria-describedby="`sent-${row.key}`"
                @change="update(row, { output: ($event.target as HTMLSelectElement).value })"
              >
                <option value="" disabled>{{ t('rows.mappingEditor.chooseOutput') }}</option>
                <option v-if="unknownOutput(row)" :value="unknownOutput(row)!">
                  {{ t('rows.shared.current', { value: unknownOutput(row) }) }}
                </option>
                <optgroup v-for="g in outputGroups" :key="g.grp" :label="groupLabel(g.grp)">
                  <option v-for="o in g.items" :key="o.name" :value="o.name">
                    {{ optionText(o) }}
                  </option>
                </optgroup>
              </select></template>
              <template #input><b>{{ label }}</b></template>
              <template #function><b>{{ fnText(row) }}</b></template>
            </i18n-t>
          </p>
          <label class="sr-only" :for="`out-${row.key}`">
            {{ t('rows.mappingEditor.outputLabel', { input: label }) }}
          </label>

          <div class="row-actions">
            <button
              class="btn btn--small btn--quiet"
              type="button"
              :aria-expanded="expandedKey === row.key"
              @click="expandedKey = expandedKey === row.key ? null : row.key"
            >
              {{ expandedKey === row.key ? t('rows.mappingEditor.hideDetails') : t('rows.mappingEditor.details') }}
            </button>
            <button class="btn btn--small btn--danger" type="button" @click="remove(row)">
              {{ t('rows.mappingEditor.remove') }}
            </button>
          </div>

          <div v-if="expandedKey === row.key" class="details">
            <FunctionPicker
              :fn="row.function"
              :params="row.params"
              @update="(fn, params) => update(row, { function: fn, params })"
            />

            <div class="field">
              <label :for="`act-${row.key}`">{{ t('rows.mappingEditor.actionLabel') }}</label>
              <input
                :id="`act-${row.key}`"
                class="input"
                type="text"
                :value="actionFor(row)"
                :placeholder="t('rows.mappingEditor.actionPlaceholder')"
                @input="setAction(row, ($event.target as HTMLInputElement).value)"
              />
              <p class="hint">{{ t('rows.mappingEditor.actionHint') }}</p>
            </div>

            <div class="field">
              <label :for="`c-${row.key}`">{{ t('rows.mappingEditor.noteLabel') }}</label>
              <input
                :id="`c-${row.key}`"
                class="input"
                type="text"
                :value="row.comment ?? ''"
                @input="update(row, { comment: ($event.target as HTMLInputElement).value || null })"
              />
              <p class="hint">{{ t('rows.mappingEditor.noteHint') }}</p>
            </div>
          </div>
        </template>
      </li>
    </ul>

    <button class="btn btn--small" type="button" @click="add">{{ t('rows.mappingEditor.add') }}</button>
  </div>
</template>

<style scoped>
.editor {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
}

header {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  flex-wrap: wrap;
}
header h3 {
  margin: 0;
  font-size: var(--text-lg);
}
header code {
  color: var(--ink-faint);
  font-size: var(--text-xs);
}

.rows {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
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
