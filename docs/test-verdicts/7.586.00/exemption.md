---
item: 7.586.00
change: exemption e2e live-only f109d9bd7f91
proposed_by: voc-mp-d/author
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

Agreed. The reason's digest is f109d9bd7f91. 7.586.00 (route-split slice C3, voc-mp-d's working 7.605.00) changes only the email intake worker: once the
deployment has moved into default, an email to one of the deployment's aliases is default's (its message stamped with
default's id, its rows under default's keys), and without voc-workspaces the worker fails closed. No browser reaches
that worker, and the move holds only after the cut-over's mark, which only M3's cut-over script writes on a deployed
stack (its run --apply still refused); no dev mock or e2e fixture writes one. So the e2e layer is live-only, checked in
M3's rehearsal on a staged stack after its close as the reason says: an email to a deployment alias lands in default,
none in the deployment's old keys. Below the browser, its 27 registered tests are recorded at this train, each red at
its own assertion on a break of its rule.

Judged on voc-lead's train 58 at ad1817090 with the landing fix staged (tree 87e705c5), in a scratch tree made equal to
it.
