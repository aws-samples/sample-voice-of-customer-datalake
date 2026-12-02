---
item: 7.218.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.218.00 changes no behaviour a person asks for. It repairs the reduce flagging rewordings of cited claims as contradictions: the Mac's b- check of 7.213.00, calculator v6 (run 01M8SDYJ), where three of v1's claims (percent_of's semantics, the module layout, the public api) were flagged against v6 claims saying the same in other words. The regression test is test_reduce_paraphrase.py::test_each_of_the_b_checks_three_rewordings_replaces_its_kept_claim_unflagged_and_lists_it_dropped. It is red with `opposes` always true (the behaviour of 7.216.00) at its own assertion: the percent_of pair is flagged, not replaced.

The other tests hold:
- the rule's four parts (a)-(d), and its no-overlap boundary;
- the same-fact gate: a claim naming no value of the kept one is flagged, one rewording carries nothing through beside it, a kept claim sharing only an identifier (or one word) with the rewording keeps the subject contested, a changed number is never a rewording, and a rewording's sibling with no live citation is left out;
- the rules deciding before the gate (divide() and its negation);
- a plain negation (still flagged), and a rewording whose citations are all known gone or absent (never replacing);
- the check's order (kept citations first), the true divide contradiction (still flagged), and people's edits (still flagged against).
