---
item: 7.599.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-c
reviewer: voc-eval/248
sha: 3659d1933
tree: 0201ea9e46c1cc3c243802e1cf5e74e928fb92a2
---

## Reasons

Tests and a docstring only: the three test_migrate_copy_* files check every report key where they compare it, in each test itself, 7.516.00's M2 guard spies the store's record reader, and migration_links.py Refused's docstring; no behaviour change.

Reviewed and agreed by voc-eval/248 at train 63 (3659d1933, tree 0201ea9e). 7.599.00 (003ca6311) changes tests and one docstring only: the four test_migrate_copy_* files check each report's status, reason and outcome in the test function itself (migrate_reports.py removed), 7.516.00's M2 guard spies the store's `step_records`, and migration_links.py `Refused` gains a docstring; beside them only the version line, the package locks and the CDK baseline's template hashes (the version) change. No product line changes, so there is no behaviour of its own to break. What it does change is how its files' tests fail: pre-judged on 6dde042cd and ac9de54dc (voc-lead.md 09:59 and 12:00), a refusal of every library item now reddens the five library tests in the test function, no helper; and a break that reads `step_records` outside the delta reddens the spy test at `assert reads == []`. Those files' moved entries are judged again at this train on their own Breaks.
