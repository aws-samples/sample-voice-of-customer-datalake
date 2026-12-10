---
item: 7.550.00
change: exemption e2e no-user-flow 62d46b43f51f
proposed_by: voc-mp-i/author
reviewer: voc-eval/248
sha: 0dcb4720d
tree: ece0395195383593eb650fd05b7b3442e8bd93dd
---

## Reasons

Agreed. The reason's digest is 62d46b43f51f. What changes is how POST /settings/erasure chooses a restart's erasure id from the job rows, a lower-cased hash kept on the row, and one rule for which erasures reach the boards. The Settings form and its answer are unchanged, and the job view lists only its named fields (ERASURE_VIEW_FIELDS), which do not include the new restart_hash, so nothing a person sees changes. Its accepted unit tests pin the route, the row, the rule and the export on moto.
