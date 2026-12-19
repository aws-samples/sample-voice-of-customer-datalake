---
item: 7.340.00
change: exemption e2e live-only a48ca2b1fb1f
layer: e2e
approved: 2026-12-19T15:47:00Z
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
---

## Reasons

The owner, 2026-12-19, through the Mac VoC (15:47 UTC): "extend 7.340.00's e2e gap (E3, email intake per workspace) by 14 days, to 2027-01-02 14:36 UTC." Their 12-05 approval expired at 14:36 today. Why the live pass cannot run yet (the Mac): b- has no email inbox (deploy-b.sh sets no -c inboundEmailDomain; the one VoC receipt rule writes to the main-line deployment's bucket). The closing pass stays as the owner worded it on 12-05: a mail to feedback@ and one with a workspace's alias in Bcc, each arriving as feedback in its workspace with channel email, once b- has an inbox (the owner's setup). No pre-landing live check: the gap closes with that pass. approved is when the Mac relayed the answer; the owner named the end as 2027-01-02 14:36 UTC.
