<script setup lang="ts">
/**
 * Pick a game list by typing its name: a search box whose matches open under it
 * (searchGames: "gta 6" finds Grand Theft Auto VI). The ARIA combobox pattern, so it
 * works the same by keyboard (arrows, Enter, Escape) and by one click on a match;
 * nothing needs a key held. Empty means no game: the profile's own labels show, and
 * the clear button goes back to that.
 *
 * With `freeText`, what is typed is the value even when no list matches (a new
 * profile may be for a game nobody has sent a list for yet); without it, leaving the
 * box puts back the game last picked.
 *
 * It is a drop-down and looks like one: the arrow on the right opens the whole list,
 * and the hint inside the box goes the moment it is clicked.
 */
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { searchGames } from '@/lib/gameSearch'

const props = defineProps<{ modelValue: string; names: string[]; freeText?: boolean; label?: string; wide?: boolean; placeholder?: string }>()
const emit = defineEmits<{ 'update:modelValue': [name: string] }>()

const { t } = useI18n()
const uid = `game-picker-${Math.random().toString(36).slice(2, 8)}`
const input = ref<HTMLInputElement | null>(null)
const query = ref(props.modelValue)
const open = ref(false)
const active = ref(0)
/** The arrow opens every game, whatever is typed; typing narrows again. */
const all = ref(false)

// The picked game shows in the box whenever it changes from outside (a profile's
// game, an import, a removal).
watch(
  () => props.modelValue,
  (v) => {
    query.value = v
  },
)

const label = computed(() => props.label ?? t('pad.games.game'))

/** Typing narrows the list; a box still showing the picked game lists them all. */
const matches = computed(() =>
  searchGames(
    props.names,
    all.value || (!props.freeText && query.value === props.modelValue) ? '' : query.value,
  ),
)

function show() {
  open.value = true
  active.value = Math.max(0, matches.value.indexOf(props.modelValue))
}

function onInput() {
  all.value = false
  open.value = true
  active.value = 0
  if (props.freeText) emit('update:modelValue', query.value)
}

function pick(name: string) {
  emit('update:modelValue', name)
  query.value = name
  open.value = false
}

/** Leave the box as it was: the picked game (or, free text, what was typed), the list closed. */
function close() {
  open.value = false
  all.value = false
  if (!props.freeText) query.value = props.modelValue
}

/** The arrow: open the whole list (focus stays in the box), or close it. */
function toggle() {
  if (open.value) return close()
  all.value = true
  input.value?.focus()
  show()
}

function clear() {
  emit('update:modelValue', '')
  query.value = ''
  open.value = false
  nextTick(() => input.value?.focus())
}

function onKey(e: KeyboardEvent) {
  const n = matches.value.length
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    e.preventDefault()
    if (!open.value) return show()
    if (n) active.value = (active.value + (e.key === 'ArrowDown' ? 1 : n - 1)) % n
    nextTick(() => document.getElementById(`${uid}-${active.value}`)?.scrollIntoView?.({ block: 'nearest' }))
  } else if (e.key === 'Enter') {
    if (open.value && matches.value[active.value]) {
      e.preventDefault()
      pick(matches.value[active.value]!)
    }
  } else if (e.key === 'Escape') {
    if (open.value) {
      e.preventDefault()
      e.stopPropagation()
      close()
    }
  }
}

const activeId = computed(() =>
  open.value && matches.value.length ? `${uid}-${active.value}` : undefined,
)
</script>

<template>
  <div class="game-picker" :class="{ wide }">
    <label :for="`${uid}-input`">{{ label }}</label>
    <div class="box">
      <input
        :id="`${uid}-input`"
        ref="input"
        v-model="query"
        type="text"
        role="combobox"
        autocomplete="off"
        spellcheck="false"
        :placeholder="placeholder ?? t('pad.games.searchPlaceholder')"
        :aria-expanded="open"
        :aria-controls="`${uid}-list`"
        aria-autocomplete="list"
        :aria-activedescendant="activeId"
        data-test="game"
        @input="onInput"
        @focus="show"
        @click="show"
        @blur="close"
        @keydown="onKey"
      />
      <button
        v-if="modelValue"
        type="button"
        class="clear"
        :aria-label="t('pad.games.clear')"
        :title="t('pad.games.clear')"
        data-test="game-clear"
        @click="clear"
      >
        <span aria-hidden="true">×</span>
      </button>
      <!-- mousedown kept from the input, as for the options: the box keeps focus -->
      <button
        type="button"
        class="arrow"
        tabindex="-1"
        :aria-label="t('pad.games.showAll')"
        :title="t('pad.games.showAll')"
        :aria-expanded="open"
        data-test="game-arrow"
        @mousedown.prevent
        @click="toggle"
      >
        <span aria-hidden="true">▾</span>
      </button>
      <!-- mousedown is kept from the input so the box does not lose focus, and close,
           before the click that picks a match lands -->
      <ul v-show="open && (matches.length || !freeText)" :id="`${uid}-list`" class="list" role="listbox" :aria-label="label">
        <li
          v-for="(name, i) in matches"
          :id="`${uid}-${i}`"
          :key="name"
          role="option"
          :aria-selected="i === active"
          :class="{ active: i === active, picked: name === modelValue }"
          data-test="game-option"
          @mousedown.prevent
          @mousemove="active = i"
          @click="pick(name)"
        >
          {{ name }}
        </li>
        <li v-if="!matches.length && !freeText" class="none" role="presentation">
          {{ t('pad.games.noMatch', { q: query }) }}
        </li>
      </ul>
    </div>
    <span class="sr-only" aria-live="polite">{{
      open ? t('pad.games.matches', { n: matches.length }, matches.length) : ''
    }}</span>
  </div>
</template>

<style scoped>
.game-picker {
  display: flex;
  flex-direction: column;
  gap: 2px;
  font-size: var(--text-sm);
  color: var(--ink-soft);
}
.box {
  position: relative;
  display: flex;
}
.box input {
  min-height: var(--target);
  width: 18rem;
  max-width: 100%;
  padding: 0 calc(2 * var(--target)) 0 var(--sp-2);
  border: 1px solid var(--line-strong);
  border-radius: var(--radius);
  font: inherit;
  font-size: var(--text-base);
  color: var(--ink);
  background: var(--paper);
}
/* In a form: as wide as the other boxes, and labelled like them (.field > label). */
.wide {
  gap: var(--sp-1);
}
.wide > label {
  font-size: var(--text-xs);
  font-weight: 600;
}
.wide .box input {
  width: 100%;
}
.box input:focus-visible {
  outline: var(--focus);
  outline-offset: var(--focus-offset);
}
/* the hint says what to do until the box is clicked, then gets out of the way */
.box input:focus::placeholder {
  color: transparent;
}
.clear,
.arrow {
  position: absolute;
  top: 0;
  right: 0;
  width: var(--target);
  height: var(--target);
  border: 0;
  background: transparent;
  font-size: 1.4rem;
  color: var(--ink-soft);
  cursor: pointer;
}
.clear {
  right: var(--target);
}
.arrow {
  font-size: 1.2rem;
  border-left: 1px solid var(--line);
  border-radius: 0 var(--radius) var(--radius) 0;
}
.arrow:hover,
.clear:hover {
  color: var(--ink);
}
.clear:focus-visible {
  outline: var(--focus);
  outline-offset: -4px;
}
.list {
  position: absolute;
  top: calc(100% + 2px);
  left: 0;
  z-index: 10;
  width: 100%;
  max-height: 20rem;
  overflow-y: auto;
  margin: 0;
  padding: var(--sp-1) 0;
  list-style: none;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius);
  background: var(--paper);
  box-shadow: 0 4px 14px rgb(0 0 0 / 18%);
}
.list li {
  display: flex;
  align-items: center;
  min-height: var(--target);
  padding: 0 var(--sp-3);
  color: var(--ink);
  font-size: var(--text-base);
  cursor: pointer;
}
.list li.active {
  background: var(--mode-soft);
  box-shadow: inset 4px 0 0 var(--mode);
}
.list li.picked {
  font-weight: 600;
}
.list li.none {
  color: var(--ink-soft);
  cursor: default;
}
</style>
