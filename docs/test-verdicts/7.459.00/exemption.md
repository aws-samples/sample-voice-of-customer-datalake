---
item: 7.459.00
change: exemption e2e no-user-flow f795c823216c
proposed_by: voc-mp-e/m3
reviewer: voc-eval/248
sha: 833b482ac
tree: 74956a9505ef09d690ff541b794b99cc9bfc11df
---

## Reasons

Agreed. The reason's digest is f795c823216c. Reviewed by voc-eval for voc-eval2, whose session was not running. Read against the staged change: the operator's cut-over script (migrate_cutover.py `run`: the freeze, M2's steps rerun inside M3's one hold as the delta, the counts' check, the lift before the release) and M2's store wiring (migrate_copy.py); `run --apply` is refused until M3-2, so nothing a person or a deployment sees changes, and the live check is M3-2's staged rehearsal. Its 36 registered unit tests are each accepted red at their own assertion, on 57 breaks of the freeze, the hold, the delta, the counts' check and the lift (among them: M1 asked again for every step, a real step's walk name dropped, an AWS error read as a refusal, a take under another holder going on, a step with more pages not run again, the run without --apply writing, a refused freeze running steps).
