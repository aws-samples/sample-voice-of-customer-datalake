---
item: 7.485.01
change: exemption e2e no-user-flow 06bbe07e9c5e
proposed_by: voc-mp-h
reviewer: voc-eval3/1
sha: 07e3d7e4e7f261809d503767955457a370dd4239
tree: ef03e12803a51cfe802353fe7f9d32888735fc65
---

## Reasons

Agreed. The reason's digest is 06bbe07e9c5e. Read against its commit: the settle of expire_processed.py, an operator's command run by hand after the cut-over under the migration lock; no page runs it, and the one route listing default's processed copies is unchanged. No deployment the e2e suites run against has a cut-over, so no browser flow reaches it; every rule is held at the unit layer against moto, each red on a break of its own. Taken for voc-eval (the Mac's 04:22).
