---
item: 7.281.00
change: kind feature -> fix
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/201
sha: 1f718b081
tree: 02093e812b8e8fe83dd9f6a400ba2cfea0885094
---

## Reasons

7.276.00's follow-ups close three more probes a non-administrator could use to tell a known address from a new one (an ask naming another's list measuring its size; accepted merging a person id with its own address; a skipped recipient not charged on the sender's own count), each pinned by a regression test red on b36240827, and remove what 7.276.00 added that nothing reads (the notice's non-admin branch and its nine strings, the mock's copy of the rule and its node test, known_first in the store). An administrator's answers are unchanged.

Agreed. Three more probes of the deployed API are closed, each pinned by a regression test red at its own assertion on its rule's break: an ask naming another user's list taken (its size measurable), `accepted` counting a person id and its own address as one, and a capped sender's skipped recipient left off their count. The removals (the notice's non-admin branch and its strings, the mock's copy of the rule and its node test, `known_first` in the store) take out what nothing read; the checks before the lookup moved from the store to the intake (`_checked_before_lookup`), and 7.276.00's tests, re-recorded on that code, each still red on the same rule's break (the external rule and the field check after the lookup, each mention of an address counted). An administrator's answers are unchanged.
