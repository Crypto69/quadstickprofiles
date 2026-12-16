<script setup lang="ts">
// The language menu in the header. A plain <select>: one press opens it, one press
// picks, the keyboard works as everywhere else, and the operating system draws the
// list at a size people already know. Each language is named in itself, so someone
// who cannot read the current one still finds theirs.
import { useI18n } from 'vue-i18n'
import { LOCALES, chooseLocale, type Locale } from '@/i18n'

const { t, locale } = useI18n()

function onChange(e: Event) {
  void chooseLocale((e.target as HTMLSelectElement).value as Locale)
}
</script>

<template>
  <label class="lang">
    <!-- a globe: the sign for "language" that needs no words -->
    <svg class="icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        d="M12 2a10 10 0 100 20 10 10 0 000-20zm0 0c2.5 2.7 3.8 6.3 3.8 10S14.5 19.3 12 22m0-20C9.5 4.7 8.2 8.3 8.2 12S9.5 19.3 12 22M2.5 9h19M2.5 15h19"
      />
    </svg>
    <span class="sr-only">{{ t('language.label') }}</span>
    <select :value="locale" @change="onChange">
      <option v-for="l in LOCALES" :key="l.code" :value="l.code" :lang="l.code">{{ l.name }}</option>
    </select>
  </label>
</template>

<style scoped>
.lang {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-1);
  color: var(--ink-soft);
}
.icon {
  width: 20px;
  height: 20px;
  flex: none;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.6;
}
select {
  min-height: var(--target);
  padding: 0 var(--sp-2);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--paper);
  color: var(--ink);
  font: inherit;
  font-size: var(--text-sm);
  font-weight: 600;
  cursor: pointer;
}
</style>
