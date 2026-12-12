---
item: 7.571.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-c
reviewer: 
sha: 
tree: 
---

## Reasons

Tests and records only: boards-public-workspace.spec.ts's API test no longer declares its 201 as an expected refusal and sends the board template's required fields, and a unit guard of the e2e suite that every declared expected status is a 4xx; no production file changes. The spec's tests are 7.515.00's and 7.557.00's, judged again there.
