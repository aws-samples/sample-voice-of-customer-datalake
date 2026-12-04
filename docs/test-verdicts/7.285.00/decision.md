---
item: 7.285.00
change: kind feature -> fix
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/206
sha: 5a0546dd9
tree: a42ed61be26a1b0d61b5385504a1afbfaf73b617
---

## Reasons

A privacy leak closed: a non-administrator holding a person id (the people POST answered a new person's id to anyone until 7.276.00) could test an address against it through an ask's recipient limits, since a list's members and an ask's recipients merge an id with its own address. person_ids from anyone but an administrator are now refused with a 403 before any people lookup on the members add, the project link and the ask, pinned by regression tests red on 5a0546dd9 (the refusal, and nothing written beside a refused id). An administrator's answers are unchanged.

Agreed. The last probe of the email-probe family is closed in the deployed API: a held person id let a non-administrator test an address against it, since a list's members and an ask's recipients merge an id with its own address. `refuse_person_ids` (participants_access.py) answers anyone else's `person_ids` with a 403 that says to add people by email, on the members add, the project link and the ask, before any people lookup; an administrator is unchanged. The regression tests are accepted, each red at its own assertion: the refusal gone (the members add answered, not the 403), and the refusal asked only after the people beside the id were taken (the address upserted and joined though the 403 comes back). 7.276.00's and 7.281.00's probe tests are re-recorded on this tree, each still red on its break.
