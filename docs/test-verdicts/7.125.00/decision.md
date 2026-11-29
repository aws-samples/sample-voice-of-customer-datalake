---
item: 7.125.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: 6101c2c9421517f5ba2015382b5ebc88127c6276
tree: 1f2f338ed68a4a279d3d252c3f12723e51a4ccad
---

## Reasons

A test fixed: the Kiro harness's continuation test failed under load because it read the paused session's transcript chunks too; it now reads only the continuing session's own (Transcript.written). No product code changes: no route, flow, card, UI or stored data. Its proof is the regression test, which forces the order that load produced and was red before the fix.
