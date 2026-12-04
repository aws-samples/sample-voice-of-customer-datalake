---
item: 7.282.00
change: exemption e2e live-only 8980b2320b09
run: live-7282-tip
sha: 59c4b87123866da21a08a1e2d62ebbe24988a003
time: 2026-12-04T10:59:37Z
evidence: docs/live-checks/7.282.00/b-live-7282-tip.txt
result: pass
recorded_by: voc-eval/208
---

## Reasons

The exemption's live check, run on b- at the deployed 59c4b8712 (7.283.00, which holds 7.282.00's code from beef518c6): an e2e user's chat logged every model call and its usage on the deployment's chat model (Sonnet 5.5, 4 calls) and no 'model profile applied' line; the server's sentence streamed once in a sharing workspace; nothing written; no errors in the window. Not exercised, as in the candidate's run: a plan step still on Haiku 5.5 (no card may be approved in the check); that half rests on run.model-profile.test.ts's surface tests.
