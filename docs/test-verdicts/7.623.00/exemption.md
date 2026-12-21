---
item: 7.623.00
change: exemption e2e live-only 0c5dd6d4a262
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: b737a8ada
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
---

## Reasons

Agreed. 7.623.00's pickers, its model resolution and its data path read 7.618.00's model check, whose verdicts come from the deployment's own Bedrock access, quotas and agreements. The e2e suite's mock cannot hold them: I read voc-datalake/frontend/mock-server.js, which serves GET and PUT /settings/model, POST /settings/model/test and GET /settings/model/capacity from canned data and has no /settings/model/check route and no Bedrock behind it. A browser test on the mock would only replay that canned data, never a check's verdict.

So the e2e layer is the live pass on b- after the deploy: the AI models page and the pickers listing only what passes, the check's words on a refused run, and the data path enriching under a refusing verdict, recorded with live-verdict. Until then the behaviour is held at the unit layer by S2a's tests registered under 7.623.00.

Judged on voc-mp-work's HEAD b737a8ada with 7.623.00's S2a hand-over applied, unstaged (voc-lead's 07:12).
