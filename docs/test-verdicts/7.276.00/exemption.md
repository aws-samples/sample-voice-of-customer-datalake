---
item: 7.276.00
change: exemption e2e live-only dd0880c03a78
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/201
sha: 1f718b081
tree: 02093e812b8e8fe83dd9f6a400ba2cfea0885094
---

## Reasons

Agreed. The reason's digest is dd0880c03a78: e498d8761034's reason without the mock's node test, which 7.281.00
removes with the mock's copy of the rule. What the item changes is the answer a non-administrator's participants write
gets, and the web pages that read those answers today are an administrator's, so no page flow can show it in a
browser.

The routes' half is pinned through the real handler. test_participants_email_probes.py's nine 7.276.00 tests are
re-recorded on 7.281.00's tree, each red at its own assertion on one rule's break: a known address answered the 409,
a members add's counts, each mention of an address counted, a project link's created count, the external rule and the
field check asked after the lookup, an ask's counts, the cap on the active recipients only, and an administrator's 409
lost. The readers' half is pinned at unit level: the wire normalizer, the assistant's add card, and the administrator's
notice.

The live check it names closes it. On b- after a deploy that holds this release, a test user who is no administrator
adds a known and a new address to a list, as a person, and to a project's link, and sends an ask naming a list. Each
pair answers alike (status and body but the address), with no counts. An administrator still gets the 409 and
added/already/created. Nothing is kept from the run.
