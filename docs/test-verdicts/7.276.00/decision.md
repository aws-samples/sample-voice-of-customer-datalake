---
item: 7.276.00
change: kind feature -> fix
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/194
sha: 33fa45225
tree: a5521cffc816e53c3d56602417095a234db2fe50
---

## Reasons

A privacy leak closed: a non-administrator's write (POST /participants/people, a list's members, a project's link, a new ask naming lists) answered differently for an email already one of the deployment's people (the 409, added/already/created, the counts, the cap and no_recipients on the active ones), so anyone signed in could probe whether an address is known. Each probe is pinned by a regression test red on 33fa45225 (test_participants_email_probes.py) and the readers by unit tests; an administrator's answers are unchanged.

Agreed. A behaviour a caller sees was wrong and is fixed: the deployment's people leaked through the answers a non-administrator's participants writes got. The fix is in the deployed API (participants_routes.py, participants_ask_routes.py, participants_store.py, participants_intake.py) and its readers (participantsSchema.ts, the add card's executor, AddResultNotice). Every probe is pinned by its own regression test through the real handler, each red at its own assertion on one rule's break and green 3/3: a known person's 409, a members add's counts, a repeated address counted per mention, a project link's created count, the external rule after the lookup, an ask's counts, the cap on the active recipients, and an administrator's 409 kept. The readers are pinned by four unit tests. Kept as a fix, the e2e layer is not required; the reviewed live-only exemption and the Mac's live check stand beside it, since the answers a non-administrator gets change.
