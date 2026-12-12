---
item: 7.575.00
change: exemption e2e live-only 7bb7fedab03a
proposed_by: voc-mp-d/author
reviewer: voc-eval2/1
sha: 1538fac19
tree: 018f9f964e279801064c592107dfb7b913108014
---

## Reasons

Agreed. The reason's digest is 7bb7fedab03a. What 7.575.00 changes answers only after the cut-over's mark exists: a
deployment whole source's erasure sentence past the move, a ballot's retryable 503 while the mark cannot be read, and
the operator's log, count and alarm text for a malformed mark. Only M3's cut-over script writes a mark, on a deployed
stack (its run --apply still refused). One precision on the reason's wording: the dev mock does have a move switch
(mock-workspaces.js `moved: true`), but it reaches only a source's enable (mock-sources.js) and the mock's agents and
workflows writes (mock-server.js `refusedAfterTheMove`), never the erasure's sentence, a ballot (the mock has no
unreadable mark) or the operator's log and alarm, which are the server's and CloudWatch's. So no browser flow reaches
these answers on a dev stack: the e2e layer is live-only, checked in M3's rehearsal on a staged stack after its close,
as the reason names. Below the browser, its registered tests drive each answer on a break of its rule.

Judged on voc-lead's train 55 at 1538fac19 (tree 018f9f964).
