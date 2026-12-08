---
item: 7.466.00
change: exemption e2e no-user-flow 4e0e9d734c2a
proposed_by: voc-mp-h
reviewer: voc-eval2/1
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
---

## Reasons

Agreed. The reason's digest is 4e0e9d734c2a. 7.466.00 is M3-3b part 3b-1, the delta's expiry of the copies whose source goes by design (`migrate_copy.py`). No page, no route a browser calls and no API answer a
person reads changes, so no browser flow can reach it. Below the browser, its 11 registered tests drive its own
code (on moto, stand-ins, or the CDK synth). Each was red at its own assertion on a break of its rule, restored byte
for byte, then green 3x.

Judged on voc-lead's train 28, frozen at f8fa1920e (tree fd6b0120), in a scratch tree checked out there; the
train's four staged landing fixes touch none of its files.
