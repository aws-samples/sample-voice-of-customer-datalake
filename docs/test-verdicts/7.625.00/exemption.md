---
item: 7.625.00
change: exemption e2e live-only b198a1dd8784
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
---

## Reasons

Agreed. 7.625.00's changes a person sees are the agents reading the model check: the AI models page saying each model's verdict (a pick that stopped passing kept as its option and said so, what Automatic runs, a fall, not confirmed, Check again), the Registry's and Run now's pickers refusing a model the check fails at its field, an engineering run's start falling within its family or refused in the check's words, and a plan step under the check. Each is decided against the deployment's own check row, Bedrock and, for the runs, the engineering runtime. The e2e suite's mock holds none of them: frontend/mock-server.js answers `GET /settings/model` with a canned list that has no `model_check` part and no unavailable models, and this release adds only a `POST /settings/model/check` that starts nothing.

Note for the backlog, not a blocker: the AI models page's words are drawn from the API's answer alone, so they could be scripted on the mock as a `model_check` part in that canned answer. That is new mock work, which the scope rule keeps out without the owner, as at 7.624.00. The page's words for each verdict are held at the unit layer (AiModelSection.modelCheck.test.tsx, surfaceNotes, the schema's and the client's tests), and the pickers' and the start's refusals too (RoleModelSetting, useRunModelOffer, test_engineering_start_model_check.py).

So the e2e layer is the live pass on b- after the deploy: the AI models page's words, the Registry's and Run now's pickers, and a run's start under the check, each recorded with what was done to see it, with live-verdict.

Judged on voc-mp-work's HEAD 956c28fc7 with 7.625.00's parts so far applied, unstaged (voc-lead's 15:02).
