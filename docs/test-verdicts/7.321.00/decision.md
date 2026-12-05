---
item: 7.321.00
change: kind feature -> plumbing
proposed_by: voc-mp-i/author
reviewer: voc-eval2/1
sha: c92ac348a
tree: f9877e613d9b0839a347874122bdcdf655a64535
---

## Reasons

Behind the projects' switch (off by default; RESOLVE): with it off no route, row, parameter or answer changes. With it on, a workspace admin's existing tokens route (PUT /settings/design-system/integrations) keeps the workspace's own Figma and GitHub tokens in its credentials parameter, its design system's integrations status and its references' reads use them, and a Figma reference is added and refreshed there, all through the same routes and page the deployment uses; the unit and CDK cases pin it (six registered: five pytest, one vitest; beside them the slice's other new and changed cases in the same files, listed in the CHANGELOG). As 7.313.00 and 7.335.00, plumbing.

Review (voc-eval2/1), agreed: kind plumbing. Read at 25d35994e (tree 8d8c906c), stacked on 7.335.00, in a scratch tree
equal to it. With the switch off, every changed path is the deployment's, as before:
- **The route.** `PUT /settings/design-system/integrations` now takes `_require_design_admin`: `_context_scope` gives
  `DEPLOYMENT` while `RESOLVE` is off, and `require_settings_admin(event, None)` is `require_admin`, the old gate.
  With no workspace it reads and writes `DESIGN_INTEGRATIONS_SECRET_ARN` as before (the same `_updated_tokens` rules,
  the same 500 when the secret is not configured).
- **The reads.** `_design_tokens(None)` is `_read_integration_secret()`, so the design system's `integrations` and
  the reference worker's `secrets` are the deployment's, as before.
- **The kinds.** `WORKSPACE_REFUSED_KINDS` losing `figma` changes only a workspace's request.
- **The IAM.** The settings role gains `ssm:GetParameter` and `PutParameter` on
  `ws_{26 ?}/credentials/_design_tools` alone, with KMS through SSM, and no delete. The Lambda is handed the prefix
  and key environment.
- **Its tests.** All 6 are accepted, each red on a break of its own, then green 3x:
  - the audit naming every field, not only the changed ones;
  - the view's tokens status put back to none in a workspace;
  - a workspace's reference reads given no tokens;
  - Figma refused in a workspace again;
  - a design-tool save writing when nothing changed (Hypothesis finds `{}` -> `{}`);
  - the SSM grant widened to `credentials/*`.
- **Moved entries.** 7.300.00's 10 and 7.313.00's 7 are re-recorded here, each red on its earlier break and green
  3x. One break was remade where the code moved (`_context_scope` no longer names `DESIGN_OBJECT_ROUTES`).
- **Notes, not blockers (after the flip only):**
  - the audit row is written before the parameter, so a failed write leaves a row naming a change that was not made,
    as the docstring says. A retry writes both;
  - a token read that fails reads as none, so a Figma refresh then records "cannot open" (the CHANGELOG's Open);
  - for the load model: a workspace's design system read adds one GetParameter, and a tokens save adds one
    GetParameter, one PutParameter and one audit PutItem.
- **On the train** as 7.321.00 (first judged as 7.337.00 at 25d35994e): every record replayed at c92ac348a (tree f9877e61), in a scratch tree equal to it, each test red on its break again, then green 3x, and accepted.
  The worker-tokens test is the replacement `..._never_the_deployments` (accepted on the train, red with 7.313.00's rule put back). The Figma refresh test's break is remade at the refresh route, since `WORKSPACE_REFUSED_KINDS` is gone (7.322.00). The old `..._nor_the_browser` entry is left for voc-lead to drop (no test).
