---
item: 7.624.00
change: exemption e2e live-only 81e6fdd59f2e
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: d66fc1a34
tree: 25887c961b6240a9060217009c6c052f3427e417
---

## Reasons

Agreed. 7.624.00's one change a person sees is the chat refused in the model check's words when no model of its walk passes. That refusal is decided by the stream Lambda against the deployment's own check row and Bedrock, which the e2e suite's mock cannot hold: frontend/mock-server.js scripts `POST /chat/stream` as a fixed AG-UI frame sequence, with no check row, no Bedrock and no frame carrying the `MODEL_UNAVAILABLE` code. Its two importer fixes have no screen at all (a page or a send failing inside an ingestor's run).

Note for the backlog, not a blocker: the panel's display of a refusal could be scripted on the mock as one more stream frame (a RUN_ERROR with that code); that is new mock work, which the scope rule keeps out without the owner, and the panel's words for the code are held at the unit layer (AssistantPanel.modelUnavailable.component.test.tsx).

So the e2e layer is the live pass on b- after the deploy: the chat runs and walks, its refusal words shown when a refusing verdict can be set up, and a web reviews and an app store run complete with their reviews stored, recorded with live-verdict.

Judged on voc-mp-work's HEAD d66fc1a34 with 7.624.00's hand-overs applied, unstaged (voc-lead's 10:22).
