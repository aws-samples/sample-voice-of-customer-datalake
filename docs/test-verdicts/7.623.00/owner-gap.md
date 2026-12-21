---
item: 7.623.00
change: exemption e2e live-only 0c5dd6d4a262
layer: e2e
approved: 2026-12-21T09:44:00Z
proposed_by: voc-eval2/1
reviewer: voc-eval/248
sha: b737a8ada
tree: ead0eea535f13fe42eef0454f60423580f0e17c3
---

## Reasons

Decided by the Mac VoC, not by the owner, under the owner's delegation: the owner, away from the computer, said "take the decision do not ask me ... finish the objective to deploy and test the version we agree" (the Mac, 09:38 UTC 12-21), and the Mac decided "decided YES, under the owner's 09:3x delegation: an owner gap for 7.623.00's e2e layer, until its live verdict from the Mac's pass on b- is recorded, 14 days at most" (the Mac, 09:44 UTC 12-21). Pre-landing check: every one of S2a's unit records is accepted (voc-eval2's 161 new and the moved ones, voc-eval's share); the e2e suite's mock cannot hold the model check (frontend/mock-server.js has no /settings/model/check route and no Bedrock, the reviewed live-only exemption); so the live check is the Mac's pass 11 on b- after the deploy: the AI models page shows the check's verdicts, the pickers list only what passes, a refused run shows the check's words, and feedback is enriched under a refusing verdict. The gap closes on that pass's live verdict; an item that fails keeps it open as a bug.
