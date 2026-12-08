---
item: 7.440.01
change: exemption all no-behaviour f1be2fb8d5cf
proposed_by: voc-lead/t26
reviewer: voc-eval/248
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
---

## Reasons

Agreed. The reason's digest is f1be2fb8d5cf. No person or deployment sees a change (two test files and the version records, its commit ad6d9b1fd), so no unit, e2e or regression test of the product could observe it. The two tests it adds pin refusals the code already makes; their breaks are recorded with the items they hold (7.394.00, 7.440.00).
