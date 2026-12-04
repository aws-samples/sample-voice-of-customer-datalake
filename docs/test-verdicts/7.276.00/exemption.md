---
item: 7.276.00
change: exemption e2e live-only e498d8761034
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/194
sha: 33fa45225
tree: 74215924c91b5914d12e400c0c39b8ec2464a23f
---

## Reasons

Agreed. The reason's digest is e498d8761034. What the item changes is the answer a non-administrator's participants
write gets, and the web pages that read those answers today are an administrator's, so no page flow can show it in a
browser. The routes' half is pinned through the real handler: test_participants_email_probes.py's eight tests, each red
at its own assertion on one rule's break (a known address answered the 409, a members add's counts, a repeated
address counted per mention, a project link's created count, the external rule asked after the lookup, an ask's
counts, the cap on the active recipients only, and an administrator's 409 lost). The readers' half is pinned at unit
level: the wire normalizer, the assistant's add card, and the notice both ways, each red on its break. The mock's copy
is pinned by its own node test.

The live check it names closes it. On b- after a deploy that holds this release, a test user who is no administrator
adds a known and a new address to a list, as a person, and to a project's link, and sends an ask naming a list. Each
pair answers alike (status and body but the address), with no counts. An administrator still gets the 409 and
added/already/created. Nothing is kept from the run. Until its live verdict is recorded, the e2e layer stays open but
for the owner gap.
