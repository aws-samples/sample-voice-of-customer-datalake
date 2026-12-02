---
item: 7.223.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/130
sha: 0f2ae766f
tree: 77d803f58b7f8edd23078a5d1335d09f493bafa5
---

## Reasons

7.223.00 repairs a data loss the Mac's b- check of 7.218.00 found (run 01M8TR1E): the map step took the coordinator model's partial package list, so the connection's tests pack got no mapper and its notes, labelled calculator, were dropped unreported. The regression test is board/test/test_fanout_packs.py::test_a_package_with_a_pack_the_coordinator_left_out_is_fanned_out_too, red at its own assertion with the board's union removed (the code before: the shards as the coordinator listed them). The other seventeen registered tests pin:
- the board's side: the cap and its log, the map kinds, the normal form of a listed path, a stored path the shard rule refuses, and a failing listing (fails closed);
- the store's listing and its cap's log;
- the coordinator's answer;
- the run's end's routing: a note moving only when none of its citations is its own package's, never into the root by default, its draft naming its writer;
- each dropped note's report, and the added-empty report.

Agreed. The code is ca2479dd5's, and it repairs a loss a live run met, so the kind is fix. I judged all 18 tests on my own breaks: a matrix of 24 one-rule breaks over all 18, each test recorded on a break red at its own assertion, then green 3/3. The regression test is red with the board adding nothing, the state before the fix. voc-lead's three checks hold:
- a root's or a parent's note never moves: red with a note citing its own package moved anyway;
- a note about an unmapped package is dropped even when the root is mapped: red with the root taken as a holder;
- no claim text reaches a log line: red with a dropped note recorded by its claim instead of its subject.
Two breaks left every test green, and neither is a gap. A version's rows listed too gives the same set, since its package is the counter's. That one-# check is a second layer under the set and the segment decode.
