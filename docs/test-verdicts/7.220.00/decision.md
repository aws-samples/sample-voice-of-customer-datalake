---
item: 7.220.00
change: kind feature -> plumbing
proposed_by: voc-mp-e/author
reviewer: voc-eval/127
sha: 24f3a1e74
tree: 88ca6bd6fd8b90ed3bd4ccc25ff4fc5c67532477
---

## Reasons

Phase 3's switch, the fourth part of slice 3h-S8 (docs/multi-workspace.md), as 7.194.00-7.196.00: the PRD, PR/FAQ, product report and Pursue take their workspace with the seam's RESOLVE off in every deployment until the flip, so no production behaviour changes; the routes and the document generator are made ready and proved with the seam on. A plumbing item needs an accepted unit test: the sixteen registered here.

Agreed. The code is c81839e23's; only the release numbers changed, and the two guard test files carry S1c-a's merged lines. The seam's `RESOLVE` is `False` in shared/project_request_scope.py, so no request resolves a workspace in any deployment until the flip. The deployment's path passes `workspace=None` where it took the deployment before. test_the_deployments_prd_is_grounded_as_before pins that its company context and recalled memory are unchanged (red when no memory is recalled), and the seam-off case starts the deployment's job whatever the header. So no production behaviour changes, and plumbing is the right kind. All 16 of its tests are accepted on this tree, each red at its own assertion on a break of the seam it pins.
