---
item: 7.276.00
change: exemption e2e live-only dd0880c03a78
run: live-7276-tip
sha: b36240827b9f54d6d4a48cbf11cd049fcd7e025d
time: 2026-12-04T08:47:15Z
evidence: docs/live-checks/7.276.00/b-live-7276-tip.txt
result: pass
recorded_by: voc-eval/208
---

## Reasons

The exemption's live check, run on b- at the landed release b36240827 by the e2e administrator and an e2e non-administrator, with invented addresses only. A known and a new address answered alike for the non-administrator, with no counts: a person's add both 201 with what was sent and no id, never the 409; a list's members add both {accepted: 1, rejected: []}; a 161-character name both 400 with the list unchanged; a project's link both {accepted: 1, rejected: []}. The administrator still got the 409 and added/already/created. Not exercised live, by the no-send rule (the deployment can send email, and no route deletes an ask): an ask naming a list answered as a 202; only its refusal on an empty list held. That half (no counts on an ask naming a list, the cap on the people named) rests on test_participants_email_probes.py's ask cases. The cleanup left no address; no errors, 5xx, queue messages or email sends in the window.
