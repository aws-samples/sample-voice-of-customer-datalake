---
item: 7.579.00
change: exemption all no-behaviour b5b14fa3d592
proposed_by: voc-mp-e/gate
reviewer: voc-eval/248
sha: 0cee5f603
tree: 2dbe9b42f5ba5ab2a27cd0eecf40c5d7b059cf1b
---

## Reasons

Agreed. The reason's digest is b5b14fa3d592. 7.579.00 (0cee5f603) changes only the roadmap gate's own program
(scripts/feature_gate/verdict.py `_passing_line`), its tests and its records, and the version line in the package files; no
product file under voc-datalake changes. I judge by this gate, so I reviewed its change rather than relying on it:
`_passing_line` now takes a vitest test's own text to be its whole path, from the file's first `' > '` to the title's
last occurrence. The pass mark must stand before the path and no failure word may stand outside it, and "exactly 1
passed, 0 failed" is still checked on its own, so the gate is not loosened: a describe holding "failed" no longer refuses
a true passing run. Pre-judged on 09b14a6c2 (voc-lead.md 15:43): its new describe test, and its sibling's check that a
failing line still fails, are red with the old lines put back. Here, on train 56's tip with 7.572.00's `.each` gate
beneath it, the gate's whole suite (`scripts/feature_gate/test`) passes.

Its `feature -> no-behaviour` decision is reviewed too. Judged at 0cee5f603.
