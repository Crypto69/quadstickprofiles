<script setup lang="ts">
// The output function, in plain English, with its parameters. Every option comes
// from the catalog, so the UI can never offer a function the firmware rejects.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useCatalogStore } from '@/stores/catalog'
import type { FunctionParam } from '@/api/types'
import type { MessageSchema } from '@/i18n'

const props = defineProps<{ fn: string; params: FunctionParam[] }>()
const emit = defineEmits<{ update: [fn: string, params: FunctionParam[]] }>()

const { t } = useI18n()
const catalog = useCatalogStore()

type ParamKey = keyof MessageSchema['rows']['functionPicker']['param']

const functions = computed(() => catalog.catalog?.functions ?? [])
/** An empty function cell is written back empty, but the device reads it as `normal`. */
const fnName = computed(() => props.fn || 'normal')
const current = computed(() => catalog.functionsByName.get(fnName.value) ?? null)
/**
 * A function name an imported file brought in that the firmware does not know. It is
 * still the row's real value, so it is shown as the first option, marked "(current)",
 * and said to be read as `normal`, instead of the list quietly showing something else.
 */
const unknownFn = computed(() =>
  catalog.catalog && !current.value ? fnName.value : null,
)
const maxParams = computed(() => current.value?.max_params ?? 0)

/**
 * Names, hints and firmware defaults for the parameters a function takes (the name
 * and hint are messages under `rows.functionPicker.param.<key>`). Read from
 * the firmware's DataFlow.c (via QCM's FunctionParameters.cs), not from a guess: a
 * wrong label here writes a number into the wrong slot on the device.
 *
 * `default` is what the firmware uses when the parameter is absent. It is shown as a
 * placeholder, and used to fill an earlier slot when a later one is set, so the
 * emitted list is always positional.
 */
const PARAM_META: Record<string, { key: ParamKey; default: number }[]> = {
  repeat: [
    { key: 'repeatRate', default: 5 },
    { key: 'repeatDelay', default: 2000 },
  ],
  pulse: [
    { key: 'pulseLength', default: 100 },
    { key: 'pulseCount', default: 1 },
  ],
  duty: [{ key: 'dutyCycle', default: 100 }],
  greater_than: [
    { key: 'greaterThreshold', default: 50 },
    { key: 'greaterUpper', default: 100 },
  ],
  less_than: [{ key: 'lessThreshold', default: 50 }],
  force_off: [{ key: 'forceOffDelay', default: 0 }],
  delayed_latch: [{ key: 'latchHold', default: 500 }],
  delay_off: [{ key: 'delayOffExtra', default: 200 }],
  delay_on: [
    { key: 'delayOnDelay', default: 200 },
    { key: 'delayOnFor', default: 0 },
  ],
  tap: [
    { key: 'tapLength', default: 300 },
    { key: 'tapPress', default: 100 },
  ],
  increment_value: [
    { key: 'valueStep', default: 1 },
    { key: 'valueEvery', default: 200 },
  ],
  decrement_value: [
    { key: 'valueStep', default: 1 },
    { key: 'valueEvery', default: 200 },
  ],
}

/**
 * The largest parameter the firmware stores (a 14-bit field), from the catalog so
 * the box and the core validator agree. Out-of-range values are an export-blocking
 * finding from the validator; the box just says so first. The fallback only
 * matters before the catalog has loaded, and it is the firmware's own limit.
 */
const maxParam = computed(() => catalog.catalog?.limits.max_function_param ?? 16383)

const paramMeta = computed(() => (PARAM_META[fnName.value] ?? []).slice(0, maxParams.value))

/**
 * A parameter the file holds as a non-numeric token. It round-trips untouched, so
 * the box has to show it rather than render blank — a `type="number"` input drops a
 * value it cannot parse, and typing over the blank would silently delete the token
 * without the user ever seeing what was there.
 */
function isText(i: number) {
  return typeof props.params[i] === 'string'
}

function pick(name: string) {
  // A newly chosen function starts bare, the way every row in the fixtures is
  // written: the firmware applies its own defaults when a parameter is absent, and
  // the boxes show those defaults as placeholders. Writing them out would change
  // the file for no gain.
  emit('update', name, [])
}

/**
 * Parameters are positional, so clearing box i means "this one and everything after
 * it are absent" — the firmware cannot skip a slot. Setting a later box first fills
 * the earlier ones with their firmware defaults, so what is emitted is what the
 * device will see. Decimals are truncated, as the firmware's atoi would do.
 */
function setParam(i: number, raw: string) {
  const text = raw.trim()
  const n = Number(text)
  if (text === '' || !Number.isFinite(n)) {
    emit('update', fnName.value, props.params.slice(0, i))
    return
  }
  const next = [...props.params]
  while (next.length < i) next.push(paramMeta.value[next.length]?.default ?? 0)
  next[i] = Math.trunc(n)
  emit('update', fnName.value, next)
}
</script>

<template>
  <div class="picker">
    <div class="field">
      <label for="fn">{{ t('rows.functionPicker.label') }}</label>
      <select id="fn" class="input" :value="fnName" @change="pick(($event.target as HTMLSelectElement).value)">
        <option v-if="unknownFn" :value="unknownFn">{{ t('rows.shared.current', { value: unknownFn }) }}</option>
        <option v-for="f in functions" :key="f.name" :value="f.name">
          {{ f.name }} — {{ f.description }}
        </option>
      </select>
    </div>

    <i18n-t v-if="unknownFn" keypath="rows.functionPicker.unknown" tag="p" class="hint doc unknown" scope="global">
      <template #function><b>{{ unknownFn }}</b></template>
      <template #normal><b>normal</b></template>
    </i18n-t>

    <p v-if="current?.description" class="hint doc">{{ current.description }}</p>

    <div v-if="paramMeta.length" class="params">
      <div v-for="(m, i) in paramMeta" :key="m.key" class="field">
        <label :for="`p${i}`">{{ t(`rows.functionPicker.param.${m.key}.label`) }}</label>
        <input
          :id="`p${i}`"
          class="input"
          :type="isText(i) ? 'text' : 'number'"
          inputmode="numeric"
          min="0"
          step="1"
          :max="maxParam"
          :aria-invalid="isText(i) || undefined"
          :value="params[i] ?? ''"
          :placeholder="String(m.default)"
          @input="setParam(i, ($event.target as HTMLInputElement).value)"
        />
        <i18n-t v-if="isText(i)" keypath="rows.functionPicker.notWholeNumber" tag="p" class="hint hint--warn" role="alert" scope="global">
          <template #value><b class="mono">{{ params[i] }}</b></template>
        </i18n-t>
        <p class="hint">{{ t(`rows.functionPicker.param.${m.key}.hint`) }}</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.picker {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
}
.doc {
  margin: 0;
  padding: var(--sp-2) var(--sp-3);
  background: var(--paper-sunk);
  border-radius: var(--radius);
}
.hint--warn {
  color: var(--warning);
  font-weight: 600;
}
.params {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: var(--sp-3);
}
</style>
