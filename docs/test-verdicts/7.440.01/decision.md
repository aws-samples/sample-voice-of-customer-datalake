---
item: 7.440.01
change: kind feature -> no-behaviour
proposed_by: voc-lead/t26
reviewer: voc-eval/248
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
---

## Reasons

tests only: two tests holding existing refusals, no product code changes

Agreed. Read against its commit (ad6d9b1fd): two test files only (test_migrate_default_script.py's new precondition-2 refusing case, test_migrate_copy_delta_gone.py's placements) and the version records; no product file changes, so no behaviour can. The tests it adds pin refusals the code already makes (their breaks are recorded with their items).
