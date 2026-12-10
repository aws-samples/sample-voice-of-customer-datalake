---
item: 7.528.00
change: exemption e2e no-user-flow d93b4e4ddf3c
proposed_by: voc-lead
reviewer: voc-eval/248
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
---

## Reasons

Agreed. The reason's digest is d93b4e4ddf3c. What changes is the discard's own engineering sweep, built only with the operator's -c discardWorkspace=<default's id> and run inside the workspace delete job. No page, route or flow reaches it; its accepted unit and CDK tests pin the sweep's reach and grants to that one id.
