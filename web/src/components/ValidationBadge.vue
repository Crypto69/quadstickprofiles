<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Validation } from '@/api/types'
import { healthOf } from '@/stores/profiles'

const props = defineProps<{ validation: Validation | null | undefined }>()
const { t, locale } = useI18n()

const health = computed(() => healthOf(props.validation))

const text = computed(() => {
  const v = props.validation
  if (!v) return t('badge.notChecked')
  if (v.errors) return t('badge.errors', { n: v.errors }, v.errors)
  if (v.warnings) return t('badge.warnings', { n: v.warnings }, v.warnings)
  return t('badge.clean')
})

/** The badge says what the device would do, not just a count. */
const title = computed(() => {
  const v = props.validation
  if (!v) return t('badge.notCheckedTitle')
  for (const s of ['error', 'warning'] as const) {
    if (s === 'error' ? v.errors : v.warnings) {
      // the API's consequence line is English; another language has its own copy
      if (locale.value !== 'en') return t(`findings.consequence.${s}`)
      return v.consequence[s] ?? t(`badge.${s}Title`)
    }
  }
  return t('badge.cleanTitle')
})

const cls = computed(
  () =>
    ({
      errors: 'badge--error',
      warnings: 'badge--warning',
      clean: 'badge--ok',
      unknown: 'badge--info',
    })[health.value],
)
</script>

<template>
  <span class="badge" :class="cls" :title="title">{{ text }}</span>
</template>
