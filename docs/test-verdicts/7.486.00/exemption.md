---
item: 7.486.00
change: exemption e2e no-user-flow d51a5727226c
proposed_by: voc-mp-h
reviewer: voc-eval3/1
sha: 07e3d7e4e7f261809d503767955457a370dd4239
tree: ef03e12803a51cfe802353fe7f9d32888735fc65
---

## Reasons

Agreed. The reason's digest is d51a5727226c. Read against its commit: M3's delta-gone step expiring import runs' copies, an operator's migration script run under the cut-over's freeze; no page runs it and no route changes. No deployment the e2e suites run against has a freeze, so no browser flow reaches it; every rule is held at the unit layer against moto, each red on a break of its own. Taken for voc-eval (the Mac's 04:22).
