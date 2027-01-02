/**
 * @fileoverview Delete a document: the icon button of the page's action bar (a prose
 * document) and of a prototype's preview pane, with a spinner while the delete runs.
 * The caller asks first (its confirm dialog) and only shows it to an editor.
 *
 * @module components/DocumentCanvas/actions/DeleteDocumentButton
 */
import { Trash2 } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import BusyIcon from '../../BusyIcon/BusyIcon'
import { Tooltip } from '../../Tooltip/Tooltip'

export default function DeleteDocumentButton({ isDeleting, onDeleteDoc }: Readonly<{ isDeleting: boolean; onDeleteDoc: () => void }>) {
  const { t } = useTranslation('projectDetail')
  return (
    <Tooltip kind="label" content={t('documents.deleteDocument')}>
      <button type="button" onClick={onDeleteDoc} disabled={isDeleting} className="icon-btn p-2 hover:text-danger"
        aria-label={t('documents.deleteDocument')}>
        <BusyIcon busy={isDeleting} Icon={Trash2} size={16} />
      </button>
    </Tooltip>
  )
}
