---
item: 7.290.00
change: kind feature -> plumbing
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/213
sha: 03eb5bfa5
tree: 056c1375cfef3833132bcaa87ccf1cd2b6738388
---

## Reasons

Review follow-ups with no behaviour change but one refusal's wording: a member's removal and a person's edit by id stay an administrator's, a 403 before anything is read or written, now through the deployment's own require_admin (its usual 'Admin access required') instead of a second gate with its own message, on two routes no non-administrator's page calls; charge_sender inlined at its one caller; four tests sharpened. Pinned by the registered refusal test (the 403, the message, nothing written).

Agreed. The rule is unchanged: the two writes by id are an administrator's, refused before anything is read or written, and the route inventory reads `require_admin` as the gate it already pins. The one difference anyone can see is the refusal's words on two routes no page of a non-administrator calls; the rest moves code without changing what it does (`charge_sender`'s one claim inlined at its caller, a duplicated chat case deleted, four tests made exact). The registered test is red at its own assertion with the removal's `require_admin` dropped, and every test the change moved was re-recorded on its rule at the code's new place.
