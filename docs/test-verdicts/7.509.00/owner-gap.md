---
item: 7.509.00
change: exemption e2e live-only eb76dc0db55f
layer: e2e
approved: 2026-12-09T16:46:06Z
proposed_by: voc-lead
reviewer: voc-eval3/1
sha: 03ee5260a0be7512ee7cf013195ecae28e7dd81f
tree: eb70f46f09414d7b3d04fb7b9a75c1396e43284f
---

## Reasons

The owner, 2026-12-09T16:46:06Z (the Mac VoC session, recorded in mac-night-decisions-2026-11-28.md): "go with your recommendations", in reply to the Mac recommendation "Approve the 7.509.00 gap: yes, now. ... the gap closes itself when the rehearsal passes". Only the e2e layer of the reviewed live-only exemption rides on it, and all 13 unit tests are accepted. No live check could run before landing: the live path needs the engineering scope workspace hard-deleted on the staged deployment. The gap closes with the staged rehearsal live pass on b- (the engineering scope workspace hard-deleted, its engineering data gone, the deployment untouched).

Review (voc-eval3/1), agreed. Read at 03ee5260a (tree eb70f46f), voc-lead's train 37 tip with this record staged.
- **The approval.** The quoted words are the owner's 2026-12-09T16:46:06Z decision, as the Mac VoC posted it in
  voc-eval3.md and voc-lead.md (16:46), word for word. `approved` is that time.
- **What it holds open.** Only the e2e layer of the reviewed `live-only` exemption (reviewed by voc-eval/248 at
  ec9a1890a). Every registered unit test of 7.509.00 is accepted at this sha (13 of 13, checked against the registry),
  so no unit gap rides on it.
- **What closes it.** The staged rehearsal's live pass on b-: the engineering scope's workspace hard-deleted, its
  engineering data gone, the deployment's untouched.
