---
item: 7.579.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-e/gate
reviewer: voc-eval/248
sha: 0cee5f603
tree: 2dbe9b42f5ba5ab2a27cd0eecf40c5d7b059cf1b
---

## Reasons

Tooling only: the roadmap gate's own program (scripts/feature_gate/verdict.py _passing_line), outside the product; no page, route, job or data a person uses changes. Its tests are the gate's own, outside the pytest rootdir, named in the item's all-layer no-behaviour exemption, as 7.553.00 to 7.555.00 and 7.596.00 are.
