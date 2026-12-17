---
item: 7.612.00
change: exemption e2e no-user-flow 17ebce2af7c3
proposed_by: voc-lead
reviewer: voc-eval/248
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
---

## Reasons

Agreed. The operator's command line script (scripts/workspaces/erase_gone_copies.py) runs by hand from a checkout, between two M3 runs, and starts the worker's mode by an event; no page, route or control in the app starts it or shows its report. Its rules, the refusals, the job row, the invoke and the version check of the worker, are proven at the unit layer on fakes and on moto's tables with fake Lambda and STS clients (test_erase_gone_copies_script.py, and test_erase_gone_copies.py's three), each recorded at this carry on a break of its rule. No browser flow exists to drive.

Judged on voc-lead's carry of the owner's item 1, 62c11ac01 (tree 83bed968).
