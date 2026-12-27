/**
 * @fileoverview The controls of the /chat filter panel: one per scope filter, in the
 * page-filter vocabulary (source, category, sentiment, usefulness, rating + rating_dir, urgent, channel, tag).
 * Native controls only (select, checkbox), so every field is keyboard operable and labelled.
 *
 * @module pages/Chat/ScopeFields
 */
import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { useDisplayLabels } from '../../hooks/useDisplayLabels'
import { USEFULNESS_FACET_VALUES } from '../../api/feedbackFacets'
import type { UsefulnessFacet } from '../../api/feedbackFacets'
import type { ScopeFilterKey, ScopeFilters } from '../../assistant/store/chatScopeStore'
import { splitList } from './useScopeCount'

export interface ScopeOptions {
  readonly sources: readonly string[]
  readonly categories: readonly string[]
  readonly channels: readonly string[]
  readonly tags: readonly string[]
}

const SENTIMENTS = ['positive', 'neutral', 'negative', 'mixed'] as const
/** `<direction>:<stars>` options: at least 2–5 stars, at most 1–4 stars. */
const RATING_CHOICES = ['up:5', 'up:4', 'up:3', 'up:2', 'below:4', 'below:3', 'below:2', 'below:1'] as const
/** Each usefulness choice in the Categories page's words (components.json `facetFilters`; `unrated` = not scored). */
const USEFULNESS_LABEL_KEYS: Readonly<Record<UsefulnessFacet, string>> = {
  high: 'components:facetFilters.usefulnessValues.high',
  medium: 'components:facetFilters.usefulnessValues.medium',
  low: 'components:facetFilters.usefulnessValues.low',
  unrated: 'components:facetFilters.usefulnessValues.unrated',
}

interface FieldsProps {
  readonly filters: ScopeFilters
  readonly options: ScopeOptions
  readonly onChange: (next: ScopeFilters) => void
}

/** One select over a list of values, with an "any" choice that clears the filter. */
function ValueSelect({ field, label, anyLabel, values, display, filters, onChange }: Readonly<{
  field: ScopeFilterKey
  label: string
  anyLabel: string
  values: readonly string[]
  display: (value: string) => string
}> & FieldsProps) {
  const id = useId()
  const current = filters[field] ?? ''
  // A value set elsewhere (a restored scope) stays selectable even when the window no longer lists it.
  const shown = current !== '' && !values.includes(current) ? [current, ...values] : values
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className="text-[12px] font-medium text-muted">{label}</label>
      <select id={id} className="select" value={current} onChange={(e) => onChange({ ...filters, [field]: e.target.value })}>
        <option value="">{anyLabel}</option>
        {shown.map((value) => <option key={value} value={value}>{display(value)}</option>)}
      </select>
    </div>
  )
}

function ratingValue(filters: ScopeFilters): string {
  if (filters.rating === undefined) return ''
  return `${filters.rating_dir === 'below' ? 'below' : 'up'}:${filters.rating}`
}

function RatingSelect({ filters, onChange }: Omit<FieldsProps, 'options'>) {
  const { t } = useTranslation('assistant')
  const id = useId()
  // The store drops empty values, so '' clears a field.
  const pick = (value: string) => {
    const [direction, stars] = value.split(':')
    onChange({ ...filters, rating: stars ?? '', rating_dir: direction === 'below' ? 'below' : '' })
  }
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className="text-[12px] font-medium text-muted">{t('scope.rating')}</label>
      <select id={id} className="select" value={ratingValue(filters)} onChange={(e) => pick(e.target.value)}>
        <option value="">{t('scope.anyRating')}</option>
        {RATING_CHOICES.map((choice) => {
          const [direction, stars] = choice.split(':')
          return (
            <option key={choice} value={choice}>
              {t(direction === 'below' ? 'scope.ratingAtMost' : 'scope.ratingAtLeast', { count: Number(stars) })}
            </option>
          )
        })}
      </select>
    </div>
  )
}

/** Several values of one list facet (`field=a,b`, any of them), as a checkbox group; a value set elsewhere stays
 *  listed. */
function CheckGroup({ field, legend, values, display, empty, filters, onChange }: Readonly<{
  field: 'category' | 'usefulness'
  legend: string
  values: readonly string[]
  display: (value: string) => string
  empty?: string
}> & Omit<FieldsProps, 'options'>) {
  const selected = splitList(filters[field])
  const shown = [...new Set([...selected, ...values])]
  const toggle = (value: string) => {
    const next = selected.includes(value) ? selected.filter((v) => v !== value) : [...selected, value]
    onChange({ ...filters, [field]: next.join(',') })
  }
  return (
    <fieldset className="col-span-full flex flex-col gap-1">
      <legend className="text-[12px] font-medium text-muted">{legend}</legend>
      {shown.length === 0 && empty !== undefined && <p className="text-[12px] text-muted">{empty}</p>}
      <div className="flex max-h-28 flex-wrap gap-x-4 gap-y-1 overflow-y-auto">
        {shown.map((value) => (
          <label key={value} className="flex min-h-7 cursor-pointer items-center gap-1.5 text-[13px]">
            <input type="checkbox" checked={selected.includes(value)} onChange={() => toggle(value)} />
            {display(value)}
          </label>
        ))}
      </div>
    </fieldset>
  )
}

const isUsefulnessFacet = (value: string): value is UsefulnessFacet =>
  USEFULNESS_FACET_VALUES.some((known) => known === value)

export default function ScopeFields({ filters, options, onChange }: FieldsProps) {
  // The usefulness choices keep the Categories page's words (the components namespace).
  const { t } = useTranslation(['assistant', 'components'])
  const labels = useDisplayLabels()
  const plain = (value: string) => value
  const common = { filters, options, onChange }
  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
      <ValueSelect {...common} field="source" label={t('scope.source')} anyLabel={t('scope.anySource')}
        values={options.sources} display={labels.source} />
      <ValueSelect {...common} field="sentiment" label={t('scope.sentiment')} anyLabel={t('scope.anySentiment')}
        values={SENTIMENTS} display={(value) => t(`scope.sentiments.${value}`, { defaultValue: value })} />
      <RatingSelect filters={filters} onChange={onChange} />
      <ValueSelect {...common} field="channel" label={t('scope.channel')} anyLabel={t('scope.anyChannel')}
        values={options.channels} display={plain} />
      <ValueSelect {...common} field="tag" label={t('scope.tag')} anyLabel={t('scope.anyTag')}
        values={options.tags} display={plain} />
      <label className="flex min-h-9 cursor-pointer items-center gap-2 self-end text-[13px]">
        <input
          type="checkbox"
          checked={filters.urgent === '1'}
          onChange={(e) => onChange({ ...filters, urgent: e.target.checked ? '1' : '' })}
        />
        {t('scope.urgentOnly')}
      </label>
      <CheckGroup filters={filters} onChange={onChange} field="usefulness" legend={t('components:facetFilters.usefulness')}
        values={USEFULNESS_FACET_VALUES}
        display={(value) => (isUsefulnessFacet(value) ? t(USEFULNESS_LABEL_KEYS[value]) : value)} />
      <CheckGroup filters={filters} onChange={onChange} field="category" legend={t('scope.categories')}
        values={options.categories} display={labels.category} empty={t('scope.noCategories')} />
    </div>
  )
}
