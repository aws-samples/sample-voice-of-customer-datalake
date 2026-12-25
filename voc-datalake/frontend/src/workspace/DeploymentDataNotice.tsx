/**
 * @fileoverview The note a page once showed while a workspace still showed and wrote the deployment's data.
 *
 * Since 8.00.00 the shared stores (the participants, a board request's Promote, the automations, the morning brief)
 * are split per workspace on every deployment (lambda/shared/project_request_scope.py), so no workspace shows the
 * deployment's data and the note renders nothing. Kept only until the pages that still place it (Agents,
 * Participants) drop it; then this file is deleted.
 *
 * @module workspace/DeploymentDataNotice
 */

interface DeploymentDataNoticeProps {
  /** Unread: a page that showed the projects alone. */
  readonly projects?: boolean
}

export default function DeploymentDataNotice(_props: DeploymentDataNoticeProps) {
  return null
}
