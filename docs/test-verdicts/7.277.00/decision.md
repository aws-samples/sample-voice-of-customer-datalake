---
item: 7.277.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/196
sha: b36240827
tree: dc2b962b389189bf2274e2e880c05d000d70f5fc
---

## Reasons

It repairs guidance that told the approver to do what the page cannot (the Mac's 20:51 check: 'edit the kept claim', while a draft is only approved or rejected); nothing new a person uses.

Agreed. A fix of what an approver reads: knowledge/reduce.py writes the draft's flag guidance, and its "differs" heading and rewordings' line told the approver to edit the kept claim, which the page does not offer (a draft is approved or rejected). Both now say what approving and rejecting do; the dev mock's copy follows. The four regression tests are accepted, each red at its own assertion on its rule's break: the old "edit the kept claim" heading put back, the heading without what rejecting does, and the old rewordings' line put back (which also reddens the mock's own line test). 7.231.00's nine flag tests are re-recorded, each still red on its break; one break named code moved since 7.231.00 and is re-recorded on the same rule in today's reducer (`_contradicts` answering no pair opposed).
