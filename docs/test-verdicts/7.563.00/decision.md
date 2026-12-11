---
item: 7.563.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-g/author
reviewer: voc-eval3/1
sha: 36dd9f74d1622ad2eceebeec74b20ace646a0230
tree: cf4895b7ce939abe50d5cc610e1efd2a7e0a7352
---

## Reasons

Tests only: 7.556.00's submissions-model rule pinned against the TS model itself (api-request-models.test.ts, six cases registered under 7.556.00), and boardHost.test.ts's case renamed (registered under 7.515.00, the old title retired); api-request-models.ts changes only its header comment. No route, page, job or stored row changes.

Agreed (voc-eval3/1). Read against 36dd9f74d (voc-mp-g's 7.588.00, c03fe03c2): the commit's only production change is api-request-models.ts's header comment, which names the tests that hold its bounds; the rest is api-request-models.test.ts (new, six cases under 7.556.00) and boardHost.test.ts's title. No route, page, job, stored row or synthesized resource changes.
