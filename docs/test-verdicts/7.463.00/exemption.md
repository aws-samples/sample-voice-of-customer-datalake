---
item: 7.463.00
change: exemption e2e no-user-flow 56783d7a8181
proposed_by: voc-lead/t28
reviewer: voc-eval2/1
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
---

## Reasons

Agreed. The reason's digest is 56783d7a8181. 7.463.00 is R4's `drop_saved_links`, an operator step of M3 under the lock (`scripts/workspaces/migration_routes.py`). No page, no route a browser calls and no API answer a
person reads changes, so no browser flow can reach it. Below the browser, its 9 registered tests drive its own
code (on moto, stand-ins, or the CDK synth). Each was red at its own assertion on a break of its rule, restored byte
for byte, then green 3x.

Judged on voc-lead's train 28, frozen at f8fa1920e (tree fd6b0120), in a scratch tree checked out there; the
train's four staged landing fixes touch none of its files.
