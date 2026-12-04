---
item: 7.300.00
change: kind feature -> plumbing
proposed_by: voc-mp-i/author
reviewer: voc-eval2/1
sha: 9a3fe8413
tree: 6aaa9c70970a1a2646ed2c395adefc1e29a2b08e
---

## Reasons

With the projects' switch off, no behaviour change: every route this release touches takes its scope from the projects seam, whose RESOLVE flag is off on every deployment not built with -c workspacesNative=true (7.294.00), so a person sees exactly what they saw before (with it on, these routes serve the workspace's own rows, the switch's purpose, and the design objects answer the 409 until part 2); the new behaviour is reachable only with the seam on, as every 3h switch slice before it (7.103.00 onward, all plumbing). Its unit tests turn the seam on to prove the routes ready; there is no screen change for an e2e test to show.

Review (voc-eval2/1), agreed: kind plumbing. First reviewed on voc-mp-i's 5a8eceff7 (as 7.304.00). Again here, on the
carry at 9a3fe8413 with the staged tree 6aaa9c70, in a scratch tree equal to it. With the switch off, every changed
route is the deployment's, as before:
- **The scope.** `_context_scope` is `project_scope`, which answers `DEPLOYMENT` while `RESOLVE` is off, so every
  store call gets `workspace=None`, the deployment's rows, as before.
- **The gates.** `require_settings_admin(event, None)` is `require_admin(event)`. `_sees_full_config(event, None)` is
  the old hidden-category rule (an admin, not delegated). `_is_context_admin` without a workspace is `is_admin`. The
  object routes' `_require_design_objects_admin` refuses nothing without a workspace, then `require_admin`, as before.
  The carry made its refusal in a workspace the projects API's 409 `not_per_workspace_yet`, reachable only with the
  switch on.
- **The stores.** The design system's read and write now go through `get_config_item` and `put_config_item`. Without a
  workspace these are the same `get_item` (eventually consistent) and `put_item` on `SETTINGS#design_system` /
  `config` as before.
- **The rest.** The agents' and document generator's design-system blocks, the capture worker and the logo job only add
  `workspace=None`. Onboarding's objectives step reads the deployment's row while `RESOLVE` is off. The workspace
  delete's new `design_system` sweep has nothing to find: no route writes a workspace's design-system rows until the
  flip.
- **Its tests.** The 11 registered ones are accepted at this carry, each red on its break again here, then green 3x.
  `test_with_the_seam_off_...` pins the seam-off behaviour.
