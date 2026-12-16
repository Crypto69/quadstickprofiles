<script setup lang="ts">
import { RouterLink } from 'vue-router'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()
</script>

<template>
  <section class="card pad">
    <h1>{{ t('common.notFound.title') }}</h1>
    <p>{{ t('common.notFound.text') }}</p>
    <RouterLink class="btn" to="/">{{ t('common.notFound.back') }}</RouterLink>
  </section>
</template>

<style scoped>
.pad {
  padding: var(--sp-5);
}
</style>
