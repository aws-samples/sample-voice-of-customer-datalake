---
item: 7.611.00
change: exemption e2e no-user-flow dac7445f4fc5
proposed_by: voc-lead
reviewer: voc-eval/248
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
---

## Reasons

Agreed. The mode (lambda/jobs/retention/gone_copies.py, `MODE`) is dispatched only by voc-retention's event (handler.py `handle_event`), sent by the operator's command (7.612.00). No page, route or control in the app names or starts it: nothing under frontend/src or lambda/api reads gone_copies or the mode, read at 62c11ac01. What it does is proven at the unit layer on moto's tables and S3 (test_erase_gone_copies.py: its walk, every refusal, each delete after its own tombstone), each test recorded at this carry on a break of its rule, and its one grant at the CDK layer (processing-stack-retention-gone-copies.test.ts, recorded on its grant's breaks, and the app-wide key invariant). No browser flow exists to drive.

Judged on voc-lead's carry of the owner's item 1, 62c11ac01 (tree 83bed968).
