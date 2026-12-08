---
item: 7.465.00
change: exemption e2e no-user-flow 12ae946ed38b
proposed_by: voc-lead/t28
reviewer: voc-eval2/1
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
---

## Reasons

Agreed. The reason's digest is 12ae946ed38b. 7.465.00 is the old webhook address's route: a provider's delivery on `/webhooks/{plugin}`, routed by M3's mark (`plugins/_shared/base_webhook.py`); a sender's request, never a page or a person's flow. No page, no route a browser calls and no API answer a
person reads changes, so no browser flow can reach it. Below the browser, its 11 registered tests drive its own
code (on moto, stand-ins, or the CDK synth). Each was red at its own assertion on a break of its rule, restored byte
for byte, then green 3x.

Judged on voc-lead's train 28, frozen at f8fa1920e (tree fd6b0120), in a scratch tree checked out there; the
train's four staged landing fixes touch none of its files.
