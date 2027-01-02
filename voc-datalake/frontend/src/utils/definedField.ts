/**
 * @fileoverview One optional field, present only when it holds a value: `{ name, ...definedField('label', label) }`
 * builds an object whose `label` is absent rather than `undefined` (the SPA's tsconfig keeps optional properties exact,
 * so a boundary schema that parsed an optional field drops it this way before it returns the app's type).
 * @module utils/definedField
 */

/** `{ [key]: value }` when `value` is defined, else `{}`. */
export function definedField<K extends PropertyKey, V>(key: K, value: V | undefined): Partial<Record<K, V>> {
  const field: Partial<Record<K, V>> = {}
  if (value !== undefined) field[key] = value
  return field
}
