---
item: 7.594.00
change: exemption e2e live-only 946e2c322693
proposed_by: voc-mp-e/3g3c
reviewer: voc-eval2/1
sha: f48e8a99a
tree: f88d9778c1f1d3fed11abf4a2ab49ac054bdbd86
---

## Reasons

Agreed. The reason's digest is 946e2c322693. 7.594.00's deny (DenyVoiceScratchWithoutItsTag) and its D1 fix are S3 bucket-policy statements: they show only when S3
refuses a real write, which no dev mock or e2e fixture runs, and the train changes no frontend source. So the e2e layer
is live-only: a voice session in a workspace on a staged stack at M3's rehearsal, as for 7.587.00 and 7.588.00, its
parts written tagged and kept, and an untagged write there refused. Below the browser, its CDK test pins the deny's
statement exactly and is accepted at this train, red at its own assertion when the deny's actions lose s3:PutObject
(my pre-judge at 389834b0a, GO).

Judged on voc-lead's train 60 commit f48e8a99a (tree f88d9778), in a scratch tree made equal to it.
