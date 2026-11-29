---
item: 7.120.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/14
sha: 431b352de
tree: 90fe0c09fa193a6d503a4c6a41af0bc03ec149aa
---

## Reasons

A bug fixed: the Understand flow promised draft knowledge pack versions and its retrospective never made one (runtime/understand_end.py now drafts them, once per run). No new route, flow, card or UI: the drafts land in the existing knowledge store and show on the existing Understand step, with one new row kind (`KPACKRUN#<run>`, what a run drafted); the runtime's grant is the draft's alone. Its proof is a regression test of the run's end, test_engineering_understand_end.py, red before the fix.
