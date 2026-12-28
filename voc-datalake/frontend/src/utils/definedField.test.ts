/**
 * @fileoverview Tests for definedField: a defined value is the one field, an undefined one is no key at all.
 */
import { describe, it, expect } from 'vitest'
import { definedField } from './definedField'

describe('definedField', () => {
  it('holds a defined value, falsy ones included', () => {
    expect({ ...definedField('label', '') }).toStrictEqual({ label: '' })
    expect({ ...definedField('count', 0) }).toStrictEqual({ count: 0 })
  })

  it('leaves out an undefined value, key and all', () => {
    expect(Object.keys({ name: 'n', ...definedField('label', undefined) })).toStrictEqual(['name'])
  })
})
