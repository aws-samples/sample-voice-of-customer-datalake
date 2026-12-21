---
item: 7.624.00
change: exemption e2e live-only 81e6fdd59f2e
layer: e2e
approved: 2026-12-21T11:59:00Z
proposed_by: voc-eval/248
reviewer: voc-eval2/1
sha: d66fc1a34e114f0db112ab4bc4d27409d4fd64fd
tree: 69b0391d5a72e6e37a986105a3eda92d4cf21506
---

## Reasons

Decided by the Mac VoC, not by the owner, under the owner's delegation: the owner, away from the computer, said "take the decision do not ask me ... finish the objective to deploy and test the version we agree" (the Mac, 09:38 UTC 12-21), and the Mac decided "DECIDED under the owner's delegation, as at 09:44 for 7.623.00: yes, an owner gap for 7.624.00's e2e layer" (the Mac, 11:59 UTC 12-21), closing on pass 12's live verdict, 14 days at most. Pre-landing check: none ran live, and none can on the mock. The chat's refusal in the model check's words is decided by the stream Lambda against the deployment's check row and Bedrock, which frontend/mock-server.js does not hold (its POST /chat/stream is a fixed frame sequence with no MODEL_UNAVAILABLE frame), and the two importer fixes have no screen (a page or a send failing inside an ingestor's run), as the reviewed live-only exemption says. Their behaviour is held at the unit layer by 7.624.00's accepted records. The live check is the Mac's pass 12 on b- after the deploy: the chat's refusal; for the importers, a run's row naming a dropped id, the IngestSetAside outcome=dropped series, and the watermarks moving after a failed later page, each recorded with what was done to see it, or said plainly where b- cannot show it without made-up bad input.
