---
item: 7.560.00
change: exemption e2e no-user-flow 69f095138326
proposed_by: voc-mp-g/author
reviewer: voc-eval/248
sha: 6e6183324
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
---

## Reasons

Agreed. The reason's digest is 69f095138326. 7.560.00 takes a new request and a +1 off the list of routes that stay the
deployment's even with a header, so that under M3's cut-over freeze a workspace other than the marked one can still
file. The freeze row is written only by M3's cut-over script on a deployed stack (`migrate_cutover.py`, refused with
`--apply` until its preconditions), and neither the dev mock nor any e2e fixture sets it: I checked the frontend's
mocks and e2e folder, where nothing writes a freeze or answers `deployment_moving`. So no browser flow can reach the
change. Below the browser, its regression case
(`test_freeze_workspace_scoped_routes.py::test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope[POST-feature-requests]`)
drives the engagement handler under the freeze row in moto. It is red at its own assertion with the fix reverted
(`POST /feature-requests` back among the deployment's writes), then green 3/3. Its live check is M3's rehearsal on a
staged stack.

Judged on voc-lead's train 48 at 6e6183324. My runs were made in a scratch tree equal to 6e6183324 (tree 789524e2c); the
tree above is voc-mp-work's staged tree (voc-lead's landing fix), which changes none of the files this item's case reads.
