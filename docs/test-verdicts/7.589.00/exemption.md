---
item: 7.589.00
change: exemption e2e live-only 6c3b68c78c12
proposed_by: voc-mp-e/3g3c
reviewer: voc-eval/248
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

Agreed. The reason's digest is 6c3b68c78c12. 7.589.00 (part B of the engineering bucket's erasure, with its landing fix) makes an erasure by email reach the engineering runs that cite the person's erased reviews, and gates M2's objects step on the erasure's reach. Both run only in voc-retention's worker and the operator's M2 script, with `-c engineeringAgents=true`, never in a browser. I checked the frontend's sources, mocks and e2e specs: no dev mock runs the worker, the engineering agents or M2, and the one browser-visible part, the job's count of the runs' file versions deleted, is 7.582.00's ballots step, which I recorded at this train. So no browser flow reaches this item's change. Its 33 pytest and 1 CDK vitest are recorded at this sha, each red at its own assertion. The live check is M3's rehearsal on a staged stack; this gap closes only
with that live verdict or an owner-approved gap (the owner approved 3g3-c's live-only e2e gaps ahead of time,
2026-12-12 13:06 UTC, "where an evaluator finds them live-only").

Pre-judged on 6345dfc4f, 7af58d4a7 and 93b3aaf01 (voc-lead.md 13:33, 16:22 and 16:39); judged at ad1817090, staged tree 87e705c5.
