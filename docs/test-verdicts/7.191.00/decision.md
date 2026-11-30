---
item: 7.191.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-e/author
reviewer: voc-eval/97
sha: 29772712b
tree: ee211334111862458e2ee42994c7aadac9570dde
---

## Reasons

Tests only: a second regression test for 7.136.00's preview-window fix, pinning its other half (a new resize clears the check still settling). No product, config, data or stack change. Red with only that clear removed, green with it.

Reviewed again on the carry onto 7.190.00 (29772712b): the staged change is 98d54a333's line for line, only the item renumbered. Its only code is previewWindow.test.ts (one added case, 13 lines); the rest is the versions, the CHANGELOG, the registry, the earlier preview test's verdict and the stack baseline's four template hashes, whose resource names are unchanged. So the first review holds.
