---
item: 7.580.00
change: exemption e2e live-only ecf43608688a
proposed_by: voc-mp-e/3g3c
reviewer: voc-eval/248
sha: 8df117e84
tree: 94f71b765b60ff9e8fad610299875966d171cd1f
---

## Reasons

Agreed. The reason's digest is ecf43608688a. 7.580.00 (3g3-c slice 2b, with its review's fix) gives the retention worker's
erasure by email its reach over M2's engineering copies while a default migrates (`-c migrationDefault`). Without the
flag, the erasure fails closed, a window fails at the engineering marks, now the last phase, and M2's two engineering
steps refuse; the engineering objects' copy is held until the bucket's erasure is built. M1 stops declaring `family_forms`. All of it runs in the retention worker, the
operator's migration scripts and the engineering services, never in a browser. I checked the frontend's sources, mocks
and e2e specs: none names the flag, its variable, the new failure or hold, or `family_forms`, and no dev mock runs M2, the
retention worker or the engineering agents. So no browser flow reaches the change. The live check is M3's rehearsal on a
staged stack; this gap closes only with that live verdict or an owner-approved gap (the owner approved 3g3-c's live-only
e2e gaps ahead of time, 2026-12-12 13:06 UTC, "where an evaluator finds them live-only"). Below the browser, its 44
pytest and 5 CDK vitest are recorded at 8df117e84, each red at its own assertion.

Pre-judged on c96f93058 and the fix b8691bb4e (voc-lead.md 22:40 and 01:04); judged at 8df117e84, staged tree 94f71b76.
