---
item: 7.359.00
change: kind feature -> plumbing
proposed_by: voc-mp-g/author
reviewer: 
sha: 
tree: 
---

## Reasons

No behaviour anyone sees changes before the flip: with RESOLVE off no draft is started in a workspace, the deployment's draft job reads and writes exactly as before (test_prototype_draft_mode.py unchanged and green), and the generator's IAM statement holds the deployment's prototypes/* actions.
