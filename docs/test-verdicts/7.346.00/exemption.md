---
item: 7.346.00
change: exemption e2e no-user-flow 7bb01bb62529
proposed_by: voc-mp-c/author
reviewer: voc-eval3/1
sha: 4346cfeeda48c35478e65ac259bfc09d0c5d05ab
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
---

## Reasons

Agreed. The reason's digest is 7bb01bb62529. The release is two copy steps of the migration (`objectives` and
`participants`) and the listing-row hook. They run in an operator's script, `scripts/workspaces/migrate_copy.py`, from
a checkout against a deployment, under the migration lock. No route, page or tool calls them, and nothing a person
does reaches them, so neither a mock nor a deployed e2e can drive them. The unit layer pins them: the item's 22
accepted tests run the real script over moto DynamoDB and KMS, and each one is red on a break of the copy, the
listing or the families map. This exemption closes the e2e layer only. The migration's run on b- is the operator's
live check, not a person's flow.
