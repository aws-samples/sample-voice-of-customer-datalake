---
item: 7.480.00
change: exemption e2e no-user-flow e05dd0850f27
proposed_by: voc-mp-b/author
reviewer: voc-eval/248
sha: 698db5706
tree: 24e83fc53cad32a17c126eb4da1c7d847a208ec9
---

## Reasons

Agreed. The reason's digest is e05dd0850f27. Read against its commit (4347a4e30): no file under frontend/src or plugins changes; what changes is the participants' token store, the ask's delete, the erasure in a workspace and the workspace delete's token sweep, all in lambda/shared and lambda/jobs; every caller still names the deployment, so no person reaches the new form yet. Its 12 unit tests are accepted.
