---
item: 7.509.00
change: exemption e2e live-only eb76dc0db55f
proposed_by: voc-mp-d/author
reviewer: voc-eval/248
sha: ec9a1890a
tree: cb4199ab3404c268806ffe626a5d501fda623411
---

## Reasons

Agreed. The reason's digest is eb76dc0db55f. What changes is default's workspace hard-deleted like any other, which only a deployment built with -c engineeringAgents=true and -c engineeringWorkspace=<id> reaches: the existing Delete workspace card then answers 202 where part 3 answered 409. The dialog is unchanged and held by workspace-admin.spec.ts; the routes, the sweeps, the export and the erasure are held by its 13 accepted unit tests; the live check is the staged rehearsal of the cut-over, on a deployment with both settings.
