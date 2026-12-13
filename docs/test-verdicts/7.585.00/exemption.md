---
item: 7.585.00
change: exemption e2e live-only 58e6c0814593
proposed_by: voc-mp-d/author
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

Agreed. The reason's digest is 58e6c0814593. 7.585.00 (route-split slice C2, voc-mp-d's working 7.602.00) changes what happens to an S3 object outside ws/ once the
deployment has moved into default: the S3 import bucket's upload and its reprocess, a deployment-wide Run now, and a
product-doc upload under projects/ are refused and logged, the object kept. That holds only after the cut-over's mark,
which only M3's cut-over script writes on a deployed stack (its run --apply still refused); no dev mock or e2e fixture
writes one, so a browser run on the mock cannot reach the refused path, and before the mark nothing a browser reaches
changes. So the e2e layer is live-only, checked in M3's rehearsal on a staged stack after its close as the reason says:
an upload outside ws/ refused and logged (IngestorDeploymentMoved, ProductDocDeploymentMoved), the object kept, no row
in the deployment's old keys. Below the browser, its 35 registered tests are recorded at this train, each red at its own
assertion on a break of its rule.

Judged on voc-lead's train 58 at ad1817090 with the landing fix staged (tree 87e705c5), in a scratch tree made equal to
it.
