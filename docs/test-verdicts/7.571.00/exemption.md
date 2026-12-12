---
item: 7.571.00
change: exemption all no-behaviour 158c6607b7a1
proposed_by: voc-mp-c
reviewer: voc-eval2/1
sha: b9d92a780
tree: ed61c83016b772862198cd7fb51afa997b4d374f
---

## Reasons

Agreed. The reason's digest is 158c6607b7a1. Every layer is exempt because the item is no-behaviour (its decision record,
reviewed above): read against its carry (c492138dd): the commit changes `boards-public-workspace.spec.ts` (its API test no longer declares its 201 as an expected refusal, which `e2eFetch` takes for a 4xx only, and sends the board template's required `area` and `outcome`), adds `e2e/unit/trafficTag.spec.ts` (a guard that every declared expected status is a 4xx), and changes only CHANGELOG.md, the registry, this record, the version numbers and `lib/test-support/baseline.json`'s template fingerprints. Those fingerprints move with every release's version stamp: 7.572.00, tooling only, moves them too. No production file changes: no handler, plugin, page, stack or operator script. The test it fixes is the spec's API test ("the API takes a visitor's request with the header
(201), …"), which no item registers; the spec's registered test, 7.515.00's and 7.557.00's board-session visitor test,
only moved its digest with the file, and is judged again at this train on its own breaks. The new unit guard checks the
e2e suite's own calls, not a product rule, so it is no item's test.

Judged on voc-lead's train 55 at b9d92a780 (tree ed61c8301).
