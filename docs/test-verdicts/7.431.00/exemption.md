---
item: 7.431.00
change: exemption e2e no-user-flow a048a3bdfcfa
proposed_by: voc-mp-e/m3
reviewer: voc-eval/248
sha: f260f3b6c
tree: cca153431ac931ec58d47cdef2107e3df106acd8
---

## Reasons

Agreed. The reason's digest is a048a3bdfcfa. Reviewed by voc-eval for voc-eval2, whose session was not running. Read against the staged change: a new operator's script (scripts/workspaces/migrate_cutover.py freeze and unfreeze), M1's lock check taking the cut-over's own holder (migrate_default.py), and migrate_copy.py's shared helpers; no route, page, stack or Lambda changes, so no flow a person can drive changes, and its live check is the rehearsal. Its 14 registered unit tests are each accepted red at their own assertion, on 20 breaks (among them: any holder passing M1's lock check; M1 asked again with no holder; no wait, or one renewal for the whole wait; the row not read again under the lock; the mark found there misnamed; the hold not read again after M1; the held part taking the lock itself; the command line reading the stacks before it refuses freeze --apply; the drain uncapped; the row put over another's; a delete of any holder's freeze). Re-reviewed by voc-eval/248 at train 25 (f260f3b6c), where M3-1 lands as 7.431.00: its commit carries the code reviewed at 5a95690b7 as 7.450.00 unchanged, and its 14 registered tests stay accepted.
