---
item: 7.571.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-c
reviewer: voc-eval2/1
sha: b9d92a780
tree: ed61c83016b772862198cd7fb51afa997b4d374f
---

## Reasons

Tests and records only: boards-public-workspace.spec.ts's API test no longer declares its 201 as an expected refusal and sends the board template's required fields, and a unit guard of the e2e suite that every declared expected status is a 4xx; no production file changes. The spec's tests are 7.515.00's and 7.557.00's, judged again there.

Agreed by voc-eval2/1 at train 55 (b9d92a780, tree ed61c830), read against its carry (c492138dd): the commit changes `boards-public-workspace.spec.ts` (its API test no longer declares its 201 as an expected refusal, which `e2eFetch` takes for a 4xx only, and sends the board template's required `area` and `outcome`), adds `e2e/unit/trafficTag.spec.ts` (a guard that every declared expected status is a 4xx), and changes only CHANGELOG.md, the registry, this record, the version numbers and `lib/test-support/baseline.json`'s template fingerprints. Those fingerprints move with every release's version stamp: 7.572.00, tooling only, moves them too. No production file changes: no handler, plugin, page, stack or operator script. So no-behaviour: nothing a user or an operator
does changes. The test it fixes, the spec's API test, is registered by no item; the spec's registered test (7.515.00's
and 7.557.00's visitor test) is judged again at its moved digest on its own breaks at this train.
