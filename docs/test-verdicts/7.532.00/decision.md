---
item: 7.532.00
change: kind feature -> fix
proposed_by: voc-mp-h
reviewer: 
sha: 
tree: 
---

## Reasons

7.532.00 fixes two behaviours the reviews of 7.521.00 to 7.524.00 found wrong in M3's delta-gone step (a pins rule that depended on the copy steps' order; a refusal that stayed for every rerun of its freeze); nothing new is offered. Its regression tests of the two fixes fail on 7.531.00's migrate_copy.py and pass after; its routing test is coverage of an order the steps already had.
