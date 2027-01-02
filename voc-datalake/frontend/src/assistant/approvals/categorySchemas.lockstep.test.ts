/**
 * LOCKSTEP: the stream Lambda's save_categories naming (`@stream/assistant/tools/client/category-schemas`, which the
 * card parses with too) ⇄ the categories editor (CategoriesManager `toSlug`): a proposal must store the names the
 * editor would. Then the card's edited set (./categorySchemas).
 */
import { describe, it, expect } from 'vitest'
import * as stream from '@stream/assistant/tools/client/category-schemas'
import { toSlug } from '../../components/CategoriesManager/categoryEntries'
import { checkedDraft, draftOf, namesTaken, newCategories, saveCategoriesArgs } from './categorySchemas'

const category = (label: string, subcategories: string[] = [], product?: string) =>
  ({ label, subcategories, ...(product === undefined ? {} : { product }) })

describe('save_categories: the stream ⇄ the categories editor', () => {
  it.each(['Delivery', 'Late delivery', 'Zahlung  & Rechnung', 'ÜBER uns'])('stores %j as the categories editor does', (label) => {
    const folded = stream.foldedLabel(label)
    expect(stream.categorySlug(folded)).toBe(toSlug(folded.trim()))
  })
})

describe('the card’s edited set', () => {
  const stored = [{ id: 'cat_billing', name: 'billing', description: 'Billing', subcategories: [] }]

  it('starts from the proposal and is valid as it came', () => {
    const args = saveCategoriesArgs.parse({ categories: [category('Delivery', ['Late'], 'Shop')] })
    expect(draftOf(args)).toStrictEqual([{ label: 'Delivery', product: 'Shop', subcategories: ['Late'] }])
    expect(checkedDraft(draftOf(args), stored)).toStrictEqual({ ok: true, set: args })
  })

  it('names each field that is not right, and a name configured already (without regard to case)', () => {
    const checked = checkedDraft([
      { label: 'Billing', product: '', subcategories: ['ok', 'a#b'] },
      { label: 'Returns', product: 'p'.repeat(121), subcategories: [] },
      { label: 'returns', product: '', subcategories: [] },
    ], stored)
    expect(checked.ok).toBe(false)
    expect(checked.ok ? [] : [...checked.problems]).toStrictEqual(expect.arrayContaining([
      ['categories.0.label', 'taken'], ['categories.0.subcategories.1', 'label'], ['categories.1.product', 'product'],
      ['categories.2.label', 'repeated'],
    ]))
    expect(checkedDraft([], stored)).toStrictEqual({ ok: false, problems: new Map([['categories', 'none']]) })
  })

  it('makes stored categories as the editor does: fresh ids, the slug as the name, the label shown', () => {
    const set = saveCategoriesArgs.parse({ categories: [category('Late delivery', ['Lost parcel'], 'Shop')] })
    const minted: string[] = []
    const ids = (prefix: string) => {
      minted.push(prefix)
      return `${prefix}_${String(minted.length)}`
    }
    expect(newCategories(set, ids)).toStrictEqual([{
      id: 'cat_1', name: 'late_delivery', description: 'Late delivery', product: 'Shop',
      subcategories: [{ id: 'sub_2', name: 'lost_parcel', description: 'Lost parcel' }],
    }])
    expect(namesTaken(saveCategoriesArgs.parse({ categories: [category('BILLING'), category('New')] }), stored)).toStrictEqual(['billing'])
  })
})
