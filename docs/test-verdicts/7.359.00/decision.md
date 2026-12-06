---
item: 7.359.00
change: kind feature -> plumbing
proposed_by: voc-mp-g/author
reviewer: voc-eval3/1
sha: f7af9095dcfea897c690ac27b7a7d72b712d6a08
tree: 6ec8e31ed274884e8345cae6bdb1d0e40d8efa92
---

## Reasons

No behaviour anyone sees changes before the flip: with RESOLVE off no draft is started in a workspace, the deployment's draft job reads and writes exactly as before (test_prototype_draft_mode.py unchanged and green), and the generator's IAM statement holds the deployment's prototypes/* actions.
