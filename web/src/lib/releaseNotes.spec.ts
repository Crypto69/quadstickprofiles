import { describe, expect, it } from 'vitest'
import { inline, parseNotes } from './releaseNotes'

describe('parseNotes', () => {
  it('reads the CHANGELOG.md style: headings, wrapped paragraphs and bullets', () => {
    const md = [
      '### Hide unused',
      '',
      'On **The device** page, a new',
      'box.',
      '',
      '- one `force_off`',
      '  wrapped',
      '- two',
    ].join('\n')
    expect(parseNotes(md)).toEqual([
      { kind: 'heading', parts: [{ kind: 'text', text: 'Hide unused' }] },
      {
        kind: 'para',
        parts: [
          { kind: 'text', text: 'On ' },
          { kind: 'bold', text: 'The device' },
          { kind: 'text', text: ' page, a new box.' },
        ],
      },
      {
        kind: 'list',
        items: [
          [
            { kind: 'text', text: 'one ' },
            { kind: 'code', text: 'force_off' },
            { kind: 'text', text: ' wrapped' },
          ],
          [{ kind: 'text', text: 'two' }],
        ],
      },
    ])
  })

  it('keeps only https links and never turns text into markup', () => {
    expect(inline('[site](https://example.org) and [bad](javascript:alert(1))')).toEqual([
      { kind: 'link', text: 'site', href: 'https://example.org' },
      { kind: 'text', text: ' and ' },
      { kind: 'text', text: 'bad' },
      { kind: 'text', text: ')' },
    ])
    expect(inline('<img src=x onerror=alert(1)>')).toEqual([
      { kind: 'text', text: '<img src=x onerror=alert(1)>' },
    ])
  })
})
