---
item: 7.581.00
change: exemption e2e live-only d6a967c32526
proposed_by: voc-mp-d/author
reviewer: voc-eval2/1
sha: 0ed0a38e1
tree: 8bd0371ccd1b2d2b7e3ab17291ca82a846992dc3
---

## Reasons

Agreed. The reason's digest is d6a967c32526. 7.581.00 (route-split slice C1, voc-mp-d's working 7.598.00) changes only
the scheduled jobs (the ingestion ticks, the Radar scan, the memory scanner and retention, the brief dispatch, the
heartbeat, the adoption rollup) and their roles: after the cut-over's mark each leaves the deployment's branch. No page,
route or answer a browser reaches changes, and nothing behind the dev mock runs a schedule; the mark is written only by
M3's cut-over script on a deployed stack (its run --apply still refused). So the e2e layer is live-only, checked in M3's
rehearsal on a staged stack as its reason says: each job logs that the deployment moved into default and skips its
deployment branch. Below the browser, its 43 registered tests are accepted at this train, each red at its own assertion
on a break of its rule (my 02:17 pre-judge, GO). This is the finding the owner's 13:06 advance approval for slice C asks
for ("where an evaluator finds them live-only").

Judged on voc-lead's train 57 at 0ed0a38e1 (tree 8bd0371cc), in a scratch tree made equal to it.
