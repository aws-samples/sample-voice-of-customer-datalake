/**
 * @fileoverview The evidence rail's "Lineage" button (beside "Show all": two buttons at most in the row, design rule
 * 10) and the sheet it opens. The page offers it where `lineageOffered` (./lineageOffered) says so, to every reader
 * of the document, as the route allows (view level).
 *
 * @module components/DocumentCanvas/lineage/LineageDoor
 */
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Tooltip } from '../../Tooltip/Tooltip'
import LineageSheet from './LineageSheet'
import type { ProjectDocument } from '../../../api/types'

export default function LineageDoor({ projectId, document }: Readonly<{ projectId: string; document: ProjectDocument }>) {
  const { t } = useTranslation('projectDetail')
  const [open, setOpen] = useState(false)
  return (
    <>
      <Tooltip kind="description" content={t('documents:lineage.openHint')}>
        <button type="button" className="btn btn-secondary btn-sm" aria-haspopup="dialog" onClick={() => setOpen(true)}>
          {t('documents:lineage.open')}
        </button>
      </Tooltip>
      {open ? (
        <LineageSheet projectId={projectId} documentId={document.document_id} title={document.title} onClose={() => setOpen(false)} />
      ) : null}
    </>
  )
}
