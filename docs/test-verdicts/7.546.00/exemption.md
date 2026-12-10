---
item: 7.546.00
change: exemption e2e no-user-flow 82a444cd1b60
proposed_by: voc-mp-e/m3
reviewer: voc-eval2/1
sha: 3fe4e1720
tree: ce6e795515e61a649f60569b83625ee5d3213a41
---

## Reasons

Agreed. The reason's digest is 82a444cd1b60. 7.546.00 is the retention job's saved-link eraser reading M3's mark strictly, and its place in the job's phases (`lambda/jobs/retention/saved_links.py`, `handler.py`), an asynchronous worker; the CDK change is retention-worker.ts's header comment only, no grant changed. No page, no route a browser calls and no API answer a
person reads changes, so no browser flow can reach it. Below the browser, its 1 registered tests drive its own
code (on moto or the job's own table map). Each was red at its own assertion on a break of its rule, restored byte for
byte, then green 3x.

Judged on voc-lead's train 44 frozen at 3fe4e1720 (tree ce6e79551), in a scratch tree made equal to that tree.
