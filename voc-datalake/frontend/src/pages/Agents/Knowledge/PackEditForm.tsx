/**
 * @fileoverview A knowledge pack version's **Add a claim** (8.00.00, G204; api/engineeringCurationApi.ts `editPack`):
 * an administrator's own claim for the document open, on top of this version, published as the package's next version,
 * a DRAFT whose author they are, built from the same commit (its provenance). It is approved as any draft, and the next
 * refresh keeps it. The claim is one line of text; the server holds it to the bar of a mapped claim.
 *
 * @module pages/Agents/Knowledge/PackEditForm
 */
import { useId, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { engineeringCurationApi } from '../../../api/engineeringCurationApi'
import { engineeringKnowledgeKeys } from '../../../api/engineeringKnowledgeApi'
import { serverReason } from '../../../lib/errors'
import type { KnowledgeKind, KnowledgePackage, PackVersion } from '../../../api/engineeringKnowledgeApi'

/** A claim's length (knowledge/notes.py MAX_CLAIM). */
const MAX_CLAIM = 400

export function PackEditForm({ connection, pkg, version, kind }: Readonly<{
  connection: string; pkg: KnowledgePackage; version: PackVersion; kind: KnowledgeKind
}>) {
  const { t } = useTranslation('agents')
  const queryClient = useQueryClient()
  const id = useId()
  const [claim, setClaim] = useState('')
  const edit = useMutation({
    mutationFn: (text: string) => engineeringCurationApi.editPack(connection, pkg.segment, version.version, [{ kind, claim: text }]),
    onSuccess: async () => {
      setClaim('')
      await queryClient.invalidateQueries({ queryKey: engineeringKnowledgeKeys.knowledge(connection) })
    },
  })
  const document = t(`knowledge.kinds.${kind}`)
  return (
    <form className="space-y-2 rounded-md border border-border p-3" aria-label={t('curation.packEdit.title', { document })}
      onSubmit={(event) => { event.preventDefault(); if (claim.trim() !== '') edit.mutate(claim.trim()) }}>
      <label htmlFor={id} className="block text-[12px] font-semibold text-muted">{t('curation.packEdit.title', { document })}</label>
      <textarea id={id} className="input w-full" rows={2} maxLength={MAX_CLAIM} value={claim}
        onChange={(event) => { setClaim(event.target.value) }} />
      <p className="text-[12px] text-muted">{t('curation.packEdit.hint', { version: version.version })}</p>
      <button type="submit" className="btn btn-secondary btn-sm" disabled={claim.trim() === '' || edit.isPending}>
        {t('curation.packEdit.send')}
      </button>
      <p role="status" className="text-sm">{edit.isSuccess && t('curation.packEdit.drafted', { version: edit.data })}</p>
      {edit.isError && (
        <p role="alert" className="text-sm text-danger">
          {t('curation.packEdit.refused', { reason: serverReason(edit.error) ?? t('curation.retry') })}
        </p>
      )}
    </form>
  )
}
