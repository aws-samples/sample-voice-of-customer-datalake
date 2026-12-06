---
item: 7.374.00
change: exemption e2e no-user-flow 7faf394b6cf9
proposed_by: voc-mp-d/author
reviewer: voc-eval/240
sha: 1454d1a9e
tree: a272131cb28734abf6d7b950c1aa7d208d682370
---

## Reasons

Agreed. The reason's digest is 7faf394b6cf9. The Radar scan's skip is in its daily scheduled job: no route, page or person reaches it, and nothing writes the freeze row until M3; a "Scan now" is untouched. Its registered tests drive the handler against moto; each is red at its own assertion on a break of its rule (the skip after the fan-out, a workspace's own scan still running, the read's table and its failure, only the tick reading, M1's name).
