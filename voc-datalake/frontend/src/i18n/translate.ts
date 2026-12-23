/**
 * The `t` a helper takes when it formats text outside a component: any namespace's `TFunction` from
 * `useTranslation` is one. Two call shapes, a key alone or a key with its options, because since i18next 27 a
 * `TFunction` is no longer assignable to one signature whose options are optional.
 */
export interface Translate {
  (key: string): string
  (key: string, options: Record<string, unknown>): string
}
