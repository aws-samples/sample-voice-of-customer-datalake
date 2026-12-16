---
item: 7.607.00
change: retire voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py::test_the_shipped_bundle_holds_the_cards_efforts
proposed_by: voc-lead
reviewer: voc-eval/248
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
---

## Reasons

It reads only templates/orchestration/bundle.json, a compiled artifact the gate does not count as product code, with no product code between that file and its assert, so no product break can turn it red (voc-eval2, 12-16 12:18). What it guarded is held elsewhere: 7.608.00's test_orchestration_bundle_drift.py holds every shipped bundle to its sources compiled, byte for byte, and the cards' efforts as the plan sets them are pinned at their source by test_orchestration_card_effort.py's other tests. It stays in the suite.
