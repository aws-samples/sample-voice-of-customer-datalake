/**
 * The widget's size message (7.627.00): a whole, positive number of pixels, one past the cap read as the cap; anything
 * else is no message.
 */
import { describe, expect, it } from 'vitest'
import { MAX_PROTOTYPE_HEIGHT, parseWidgetMessage } from './pinMessages'

const size = (height: unknown) => ({ source: 'voc-pin-widget', type: 'size', height })

describe('the widget\'s size message', () => {
  it('reads a whole, positive height', () => {
    expect(parseWidgetMessage(size(2400))).toStrictEqual(size(2400))
  })

  it('reads a height past the cap as the cap', () => {
    expect(parseWidgetMessage(size(MAX_PROTOTYPE_HEIGHT + 1))).toStrictEqual(size(MAX_PROTOTYPE_HEIGHT))
    expect(MAX_PROTOTYPE_HEIGHT).toBe(20_000)
  })

  it('refuses a height that is not a whole positive number', () => {
    expect([0, -5, 12.5, '900', null].map((height) => parseWidgetMessage(size(height)))).toStrictEqual([null, null, null, null, null])
  })
})
