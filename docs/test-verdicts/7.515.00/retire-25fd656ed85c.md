---
item: 7.515.00
change: retire voc-datalake/frontend/src/pages/Board/boardHost.test.ts::boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own, filing closed
proposed_by: voc-mp-g
reviewer: 
sha: 
tree: 
---

## Reasons

Renamed only: F3 (a) (7.557.00) made its 'filing closed' untrue, and 7.557.00 already dropped the filingClosed flag from its assertion. The same test, unchanged but for its title, is registered for 7.515.00 as 'names the workspace on every call of a workspace's host, its cache and paths its own (filing open since 7.557.00)'
