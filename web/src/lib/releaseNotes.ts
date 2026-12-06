// The release notes the update dialog shows: the "What's new" part of a GitHub
// release, which release.yml copies from CHANGELOG.md. Only the Markdown that file
// uses: headings, paragraphs, bullets, **bold**, `code` and [links](https://…).
// Parsed into plain data and drawn by the template, never as HTML, so nothing in
// the notes can become markup.

export type Inline =
  | { kind: 'text'; text: string }
  | { kind: 'bold'; text: string }
  | { kind: 'code'; text: string }
  | { kind: 'link'; text: string; href: string }

export type Block =
  | { kind: 'heading'; parts: Inline[] }
  | { kind: 'para'; parts: Inline[] }
  | { kind: 'list'; items: Inline[][] }

const INLINE = /\*\*(.+?)\*\*|`([^`]+)`|\[([^\]]+)\]\(([^)\s]+)\)/g

export function inline(text: string): Inline[] {
  const out: Inline[] = []
  let last = 0
  for (const m of text.matchAll(INLINE)) {
    if (m.index > last) out.push({ kind: 'text', text: text.slice(last, m.index) })
    if (m[1] !== undefined) out.push({ kind: 'bold', text: m[1] })
    else if (m[2] !== undefined) out.push({ kind: 'code', text: m[2] })
    else if (/^https:\/\//i.test(m[4] ?? '')) out.push({ kind: 'link', text: m[3] ?? '', href: m[4] ?? '' })
    else out.push({ kind: 'text', text: m[3] ?? '' }) // only https links; anything else is its text
    last = m.index + m[0].length
  }
  if (last < text.length) out.push({ kind: 'text', text: text.slice(last) })
  return out
}

export function parseNotes(md: string): Block[] {
  const blocks: Block[] = []
  let para: string[] = []
  let list: string[] | null = null

  const flush = () => {
    if (para.length) blocks.push({ kind: 'para', parts: inline(para.join(' ')) })
    if (list) blocks.push({ kind: 'list', items: list.map(inline) })
    para = []
    list = null
  }

  for (const raw of md.replace(/\r\n/g, '\n').split('\n')) {
    const line = raw.trim()
    const heading = /^#{1,6}\s+(.*)$/.exec(line)
    const bullet = /^[-*]\s+(.*)$/.exec(line)
    if (!line) {
      flush()
    } else if (heading) {
      flush()
      blocks.push({ kind: 'heading', parts: inline(heading[1] ?? '') })
    } else if (bullet) {
      if (para.length) flush()
      list = list ?? []
      list.push(bullet[1] ?? '')
    } else if (list && raw.startsWith(' ')) {
      list[list.length - 1] += ' ' + line // a bullet wrapped onto the next line
    } else {
      if (list) flush()
      para.push(line)
    }
  }
  flush()
  return blocks
}
