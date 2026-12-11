---
item: 7.563.00
change: exemption all no-behaviour fdd834c84c70
proposed_by: voc-mp-g/author
reviewer: voc-eval3/1
sha: 36dd9f74d1622ad2eceebeec74b20ace646a0230
tree: cf4895b7ce939abe50d5cc610e1efd2a7e0a7352
---

## Reasons

Agreed. The reason's digest is fdd834c84c70. Read against 36dd9f74d (voc-mp-g's 7.588.00, c03fe03c2): the commit's only production change is api-request-models.ts's header comment, which names the tests that hold its bounds; the rest is api-request-models.test.ts (new, six cases under 7.556.00) and boardHost.test.ts's title. No route, page, job, stored row or synthesized resource changes. Its tests are registered under the items whose rules they hold (7.556.00, 7.515.00) and accepted there at this sha, each red at its own assertion.
