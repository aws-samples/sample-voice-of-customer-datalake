/**
 * @fileoverview (7.616.00) A run's model field (Run now, Start a run, Restart run): ModelChoiceField fed from the run's
 * offer (`useRunModelOffer`) in one place, so every field of the offer reaches all three dialogs: the harness, the
 * enabled models, the models held back for the account's data retention with the mode recorded (Fable greyed with
 * why, as the Registry shows it), and a pick the run's harness does not take said refused.
 *
 * @module pages/Agents/RunModelField
 */
import { ModelChoiceField } from './ModelChoiceField'
import type { ComponentProps } from 'react'
import type { RunModelFieldOffer } from './useRunModelOffer'

type FieldProps = ComponentProps<typeof ModelChoiceField>

export function RunModelField({ offer, ...field }: Readonly<
  Omit<FieldProps, 'harness' | 'enabled' | 'refused' | 'retentionMode' | 'refuseUnoffered' | 'creditPrice' | 'error' | 'kiroFable'>
    & { offer: RunModelFieldOffer }
>) {
  return (
    <ModelChoiceField {...field} harness={offer.harness} enabled={offer.enabled} refused={offer.refused}
      retentionMode={offer.retentionMode} kiroFable={offer.kiroFable} refuseUnoffered />
  )
}
