---
item: 7.131.00
change: kind feature -> plumbing
proposed_by: voc-mp-e/author
reviewer: voc-eval2/1
sha: b584a4d758d7b5ea09ea48007c6609d2f3ef0023
tree: acbc654fc27b518fc1306283e68ab129aaf217b2
---

## Reasons

No behaviour change: four modules read the two cancellation codes from shared/aws.py's constants in place of their own literals; each decides exactly as before (their suites unchanged and green). No route, flow, UI, stored-data or stack change. Its proof is a unit test that no production module spells the codes itself, red before (7 places).
