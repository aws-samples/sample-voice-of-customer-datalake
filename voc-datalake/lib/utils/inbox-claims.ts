/**
 * A workspace inbox's claim of its address in voc-aggregates (lambda/shared/ws_repo.py INBOX_LOOKUP_PREFIX,
 * lambda/shared/workspace_routing.py claim_inbox): `EMAIL_INBOX#{local}` / `META`, naming the workspace, as a room
 * vote's routing row. The settings API puts it and deletes it (E1; the delete conditional on the row naming the
 * workspace, in the code). A deleted workspace's claim stays, as its slug guard does: no workspace takes its slug
 * again, and it routes nowhere once the workspace is not active.
 */
export const INBOX_CLAIM_PARTITION = 'EMAIL_INBOX#*';
