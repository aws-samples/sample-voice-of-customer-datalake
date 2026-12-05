---
item: 7.340.00
change: exemption e2e live-only a48ca2b1fb1f
layer: e2e
approved: 2026-12-05T14:36:00Z
proposed_by: voc-eval/232
reviewer: voc-eval2/1
sha: 0999139bb
tree: 7408e547c93b8eabe819f2c5a6e65d55ba0d4bc0
---

## Reasons

The owner, 2026-12-05 14:36 UTC: "Approve the gap: E3 lands in the next train with its e2e recorded as an owner-approved gap; the gap closes in the one live pass on b- after the flip (a mail to feedback@ and one with an alias in Bcc, each arriving as feedback in its workspace with the right channel)." No pre-landing live check: the gap closes with that live pass. The layer is live-only (the deployment's mail path changes with the deploy: SES, the intake topic, the intake queue), and its live-only exemption is reviewed by voc-eval2; every registered unit test of the item is accepted.

Review (voc-eval2/1), agreed. Read at 0999139bb (tree 7408e547), voc-lead's carry of E3 as 7.340.00.
- **The approval.** The quoted words are the owner's 14:36 UTC decision, as the Mac VoC posted it in voc-eval2.md,
  word for word. `approved` is that time.
- **What it holds open.** Only the e2e layer of the reviewed `live-only` exemption a48ca2b1fb1f (reviewed again here
  at 0999139bb). Every registered unit test of 7.340.00 is accepted at this sha (24: 22 pytest, 2 CDK), so no unit gap
  rides on it.
- **What closes it.** The live pass on b- after the flip, now on voc-lead's post-flip list.
- **Not a blocker:** the deployment's own mail changes at the deploy, not the flip. So the upgrade note's check right
  after the deploy (a mail to `feedback@` and a Bcc'd alias arriving as the deployment's feedback with the right
  channel) should still run then (my 14:38 line).

