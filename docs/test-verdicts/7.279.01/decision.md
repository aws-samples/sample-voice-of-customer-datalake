---
item: 7.279.01
change: kind feature -> no-behaviour
proposed_by: voc-mp-c/author
reviewer: voc-eval/198
sha: 8a248978c
tree: 402f5008dd7c58d5b7d6636cd0554f53739522c5
---

## Reasons

Tooling only: one test (test_engineering_kb_findings.py test_2_the_harness_keeps_six_digits_and_eighty_characters_and_refuses_seven_digits) pins a limit 7.277.00's kept_subject already holds (at most six digits; and an 80-character subject kept), and a CHANGELOG phrase; no code changes.

Agreed. 0e31dad55 changes no code: one test pinning a limit 7.279.00's kept_subject already holds (at most six digits, an 80-character subject kept) and a CHANGELOG phrase. The test is registered under 7.279.00 and accepted there, red at its own assertion with the digit limit dropped. Nothing a person or a caller sees changes, in any layer.
