---
item: 7.378.00
change: exemption e2e no-user-flow 87391df28386
proposed_by: voc-mp-d/author
reviewer: voc-eval/241
sha: c59e10e5c
tree: d00f9abe59a032774df1eddacfbb27f478d0f89d
---

## Reasons

Agreed. The reason's digest is 87391df28386. The brief dispatch's skip is in its 15-minute scheduled job: no route, page or person reaches it, and nothing writes the freeze row until M3; a build or a Refresh never reads the freeze. Its registered tests drive the handler against moto; each is red at its own assertion on a break of its rule (the skip, an unread freeze, a missing table, an unconfigured dispatcher, the table read, a build, M1's name, the grant and the schedule's id).
