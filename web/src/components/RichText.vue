<script setup lang="ts">
/**
 * A translated sentence with a little emphasis in it, without v-html: the text is
 * never parsed as HTML, so a translation cannot inject markup.
 *
 *   **bold**   → <b>bold</b>
 *   `code`     → <code>code</code>   (keywords such as `default.csv` or `r2`)
 *
 * Everything else is plain text. Use it for prose (the Learn pages, long hints):
 *
 *   <RichText :text="t('learn.threeParts.example')" />
 *
 * For a sentence that needs a link or a component inside it, use <i18n-t> with
 * slots instead. i18n.spec.ts checks every translation keeps the English marks.
 */
import { computed, h } from 'vue'

const props = withDefaults(defineProps<{ text: string; tag?: string }>(), { tag: 'span' })

type Piece = { kind: 'text' | 'b' | 'code'; text: string }

/** Split on **…** and `…`; an unmatched mark stays as typed. */
function pieces(text: string): Piece[] {
  const out: Piece[] = []
  const re = /\*\*(.+?)\*\*|`([^`]+?)`/g
  let at = 0
  for (const m of text.matchAll(re)) {
    if (m.index! > at) out.push({ kind: 'text', text: text.slice(at, m.index) })
    out.push(m[1] !== undefined ? { kind: 'b', text: m[1] } : { kind: 'code', text: m[2]! })
    at = m.index! + m[0].length
  }
  if (at < text.length) out.push({ kind: 'text', text: text.slice(at) })
  return out
}

const parts = computed(() => pieces(props.text))

const Render = () =>
  h(
    props.tag,
    parts.value.map((p) => (p.kind === 'text' ? p.text : h(p.kind, p.text))),
  )
</script>

<template>
  <Render />
</template>
