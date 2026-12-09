---
item: 7.476.00
change: exemption e2e no-user-flow c863460b3a0c
proposed_by: voc-mp-e/m3
reviewer: voc-eval3/1
sha: 698db5706011bbda3d798443396de5e31dc25818
tree: 25b4f4f77d93f4c95c05143483be2f1e07a8f1c7
---

## Reasons

Agreed. The reason's digest is c863460b3a0c. Read against its commit: the mark's writer (scripts/workspaces/migrate_mark.py, one transaction), run's mark only after a ready verify with its opening, no lift under a mark, and the strict mark reader. No deployment the e2e suites run against (the mock, the live site) has a cut-over freeze or mark, and none can get one: M3's run --apply still refuses until M3-2, and no verify is built that lets run mark. So no browser flow reaches the change; every case is held at the unit layer, each red on a break of its own.
