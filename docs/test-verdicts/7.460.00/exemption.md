---
item: 7.460.00
change: exemption e2e no-user-flow 3b4c815161a7
proposed_by: voc-mp-e/m3
reviewer: voc-eval2/1
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
---

## Reasons

Agreed. The reason's digest is 3b4c815161a7. 7.460.00 is M3-4 part 1: the retention worker's reach to default's copies from the mark to the opening of writes (a scheduled and operator-queued worker, `lambda/jobs/retention/`, and `shared/platform_workspaces.py`). No page, no route a browser calls and no API answer a
person reads changes, so no browser flow can reach it. Below the browser, its 13 registered tests drive its own
code (on moto, stand-ins, or the CDK synth). Each was red at its own assertion on a break of its rule, restored byte
for byte, then green 3x.

Judged on voc-lead's train 28, frozen at f8fa1920e (tree fd6b0120), in a scratch tree checked out there; the
train's four staged landing fixes touch none of its files.
