---
item: 7.319.00
change: exemption e2e no-user-flow d06386f656b7
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: 7659a4429
tree: bac58a5881b392d98f1a83daa292cc9c38f3addb
---

## Reasons

Agreed. The reason's digest is d06386f656b7, of the proposal voc-mp-b made over 57e8ed55c (its registry entry,
unchanged). The item is plumbing behind the projects seam (decision.md, reviewed): with `RESOLVE` off, as in every
deployment until the flip, `_inbox_scope` returns the deployment before reading anything and the gate is the old
`require_admin`, so `GET` and `PUT /settings/email-inbox` and the feedback-type dimension answer the deployment's
inbox exactly as before (pinned by `test_with_the_seam_off_a_header_is_the_deployments_inbox` and
`test_without_a_header_the_deployments_inbox_as_before`). No page changes, and no mail is routed to a workspace yet
(E2). The workspace's own flow (its caps, its address turned on and off, the 409s) is pinned below the browser
through the settings Lambda's own routes, each of the 24 registered pytest tests red at its own assertion on its
rule's break, and the IAM by the 2 CDK tests. The page and the address end to end belong to the flip's live pass,
after E2 and E3.
