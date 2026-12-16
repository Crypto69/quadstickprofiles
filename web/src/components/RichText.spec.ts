import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import RichText from './RichText.vue'

describe('RichText', () => {
  it('turns **bold** and `code` into elements and leaves the rest as text', () => {
    const w = mount(RichText, { props: { text: 'Sip on **the centre hole** to press `r2`.' } })
    expect(w.html()).toBe('<span>Sip on <b>the centre hole</b> to press <code>r2</code>.</span>')
  })

  it('never reads the text as HTML', () => {
    const w = mount(RichText, { props: { text: '<img src=x onerror=alert(1)> **<i>x</i>**' } })
    expect(w.find('img').exists()).toBe(false)
    expect(w.find('b').text()).toBe('<i>x</i>')
  })

  it('keeps an unmatched mark as typed, and takes another tag', () => {
    const w = mount(RichText, { props: { text: 'a ** b ` c', tag: 'p' } })
    expect(w.html()).toBe('<p>a ** b ` c</p>')
  })
})
