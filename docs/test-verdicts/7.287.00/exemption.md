---
item: 7.287.00
change: exemption e2e no-user-flow 4023a6ef0c7c
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/208
sha: 8c628a660
tree: ac75f2a639a239965cc95b3c979b9e641e058064
---

## Reasons

Agreed. The reason's digest is 4023a6ef0c7c. The ask's cancel, delete and dry run are API routes for its sender or an
administrator: no page offers them, so no person's flow reaches them in a browser. The one thing a page shows is a
cancelled ask's and recipient's badge, which only a cancel through the API produces; the wire normalizer's reading of
it is accepted at unit level, red with `cancelled` dropped from the ask statuses.

The routes, the send job's stop and the delete's rows and tombstone are pinned through the real handler and job.
Thirteen of test_participants_ask_cancel.py's cases are accepted, each red at its own assertion on one rule's break:
- the sender refused or anyone allowed;
- the two 409s;
- a cancel overwritten by the job's status write;
- a pre-cancelled ask's queued recipients left unsettled;
- no read before each email;
- the stale-cancel window never passing;
- a sent ask undeletable;
- the RESPONSE tokens kept;
- the tombstone overwritten;
- a dry run written and sent, or answering counts.

`test_a_cancel_stands_when_the_job_runs_with_email_off` is not recorded: two guards hold it, so no one-place break
reddens it, and it goes back to its author. The layer is met without it.
