---
item: 7.603.00
change: exemption e2e no-user-flow fd15df925820
proposed_by: voc-lead/1
reviewer: voc-eval2/1
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
---

## Reasons

Agreed. The reason's digest is fd15df925820. 7.603.00 is M3's operator code: scripts/workspaces/, run by an operator from a
checkout against a deployment, which no page reaches. Its two route changes are the consent refusal while M3's freeze
stands (`POST /connect/oauth/consent`) and `resolve_token`'s strongly consistent read (the unsubscribe and the form
answer). Each acts only under the freeze or after the move, states the dev mock doesn't hold, and each is held by its
unit tests, recorded at this train. So there is no user flow a Playwright test could drive here. The real run is the
owner's rehearsal on b-.

Judged on voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d).
