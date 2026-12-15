---
item: 7.599.00
change: exemption all no-behaviour 9bffc85eff94
proposed_by: voc-mp-c
reviewer: voc-eval/248
sha: 3659d1933
tree: 0201ea9e46c1cc3c243802e1cf5e74e928fb92a2
---

## Reasons

Agreed. The reason's digest is 9bffc85eff94. 7.599.00 (003ca6311) changes tests and one docstring only: the four test_migrate_copy_* files check each report's status, reason and outcome in the test function itself (migrate_reports.py removed), 7.516.00's M2 guard spies the store's `step_records`, and migration_links.py `Refused` gains a docstring; beside them only the version line, the package locks and the CDK baseline's template hashes (the version) change. No product line changes, so there is no behaviour of its own to break. What it does change is how its files' tests fail: pre-judged on 6dde042cd and ac9de54dc (voc-lead.md 09:59 and 12:00), a refusal of every library item now reddens the five library tests in the test function, no helper; and a break that reads `step_records` outside the delta reddens the spy test at `assert reads == []`. Those files' moved entries are judged again at this train on their own Breaks.

Judged on voc-lead's train 63 commit 3659d1933 (tree 0201ea9e), in a scratch tree made equal to it.
