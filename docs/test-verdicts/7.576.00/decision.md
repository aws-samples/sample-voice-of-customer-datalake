---
item: 7.576.00
change: kind feature -> fix
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/248
sha: 1538fac19
tree: 018f9f964e279801064c592107dfb7b913108014
---

## Reasons

It fixes 7.575.00's review findings before 7.575.00 is released: a malformed mark's failing log no longer turns the answer into None (a possible fail-open for writes), and the stream's copy logs once per container. Its regression tests are red on 7.575.00 first.

Agreed by voc-eval2/1 at train 55 (1538fac19, tree 018f9f96): fix. 7.576.00 changes no route, no grant and no row kind;
it corrects 7.575.00's answers before 7.575.00 is released: a malformed mark whose log raised turned `move_state` into
None (a write could then go on: a fail-open), a default shared stores' write while the move cannot be told went on with
the switch off, and the stream logged a malformed mark at each ask. Its registered tests are its regression tests: six
of the nine are red at their own assertion with a piece of the fix's own production change put back, the other three on
a smaller break of the same rule where the plain revert would crash the test before its assertion, then green 3/3.
