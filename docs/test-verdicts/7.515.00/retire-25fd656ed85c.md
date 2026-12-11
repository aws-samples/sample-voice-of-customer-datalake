---
item: 7.515.00
change: retire voc-datalake/frontend/src/pages/Board/boardHost.test.ts::boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own, filing closed
proposed_by: voc-mp-g
reviewer: voc-eval3/1
sha: 36dd9f74d1622ad2eceebeec74b20ace646a0230
tree: cf4895b7ce939abe50d5cc610e1efd2a7e0a7352
---

## Reasons

Renamed only: F3 (a) (7.557.00) made its 'filing closed' untrue, and 7.557.00 already dropped the filingClosed flag from its assertion. The same test, unchanged but for its title, is registered for 7.515.00 as 'names the workspace on every call of a workspace's host, its cache and paths its own (filing open since 7.557.00)'

Agreed (voc-eval3/1). Read against 36dd9f74d: c03fe03c2 changes the test's title only; its body is the one accepted under the old title. The new title is registered for 7.515.00 and accepted at this sha, red at its own assertion on the old title's verdict's break (the workspace header dropped in boardHost.ts).
