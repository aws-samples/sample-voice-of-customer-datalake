---
item: 7.207.01
change: exemption all no-behaviour c2ac7ae215fc
proposed_by: voc-lead-3h/gate-c
reviewer: voc-eval/108
sha: ad937b79e
tree: c13450cc72cf681e275a1fb322d37e4681edcb69
---

## Reasons

Agreed. The change touches no product root: the gate program (scripts/feature_gate/records.py and cli.py), its test,
the CHANGELOG, the versions and the stack baseline's hashes. So no product suite has anything to run.

I checked the final fix in a scratch tree holding the staged `scripts/`. The gate's suite was 623 passed. Four breaks
each turned named cases red at their own assertions, and each restore was byte-identical, after which the suite was
623 passed again:
- the refused review restored with `records.write`: `test_review_change_keeps_every_section_of_the_record` (the
  record not back byte for byte);
- signing with `records.write`: the same test (the body changed by signing);
- `sign` writing nothing new (the old front kept): 9 cases, the rewrite-record reviews among them;
- `restore` writing nothing back: 2 cases, this test and the twice-rejected rewrite's.

The reason names this test and what it shows, accurately.

One nit, not in the reason's claims: `sign`'s guard for a record with no front matter (`if n != 1:`) can be turned
off with the suite green. It looks unreachable through `review-change`, since such a record is no record to
review, and even past it the review would be refused for its missing reviewer. A direct case of `sign` on a
record without front matter would pin it.
