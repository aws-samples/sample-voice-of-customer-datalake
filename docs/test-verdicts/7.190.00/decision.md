---
item: 7.190.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-e/author
reviewer: voc-eval/96
sha: 809e4643f
tree: 5110f89e847bc8c87f6f621d1c67f98345e45a65
---

## Reasons

Tests only: one spec file loads the canvas editor's lazily loaded menus module while vitest collects it, so two drag-handle specs no longer time out in a slow full run. No product, config, data or stack change; the 5 s timeout is unchanged. Its proof: with a 12 s delay injected into CanvasChrome's module, both specs fail without the preload and all 50 pass with it.

Reviewed again on the carry onto 7.188.00 (809e4643f): the staged change is 958f4505d's line for line, only the item renumbered. It touches CanvasEditor.test.tsx alone among the code (six added lines: the preload and its comment); the rest is the versions, the CHANGELOG, the registry and the stack baseline's four template hashes, whose resource names are unchanged. So the first review holds.
