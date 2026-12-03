---
item: 7.244.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/155
sha: 800d303ba
tree: dead1e20da6816ac7bcd2ff1e18a91a0cbecfe74
---

## Reasons

7.233.00 repairs a false 'contradicts' heading the Mac's b- check of 7.229.00 found (run 01M8W1GS): calculator v10's module layout claim, the same fact as v8's, was flagged as contradicting it, because 7.218.00's opposes fires on the pair. Now a flagged pair that opposes and is the same fact reads 7.231.00's 'differs' (the approver checks), still flagged and never applied; a pair that opposes and is not the same fact still reads 'contradicts'; opposes and same_fact are unchanged. The regression test is knowledge/test/test_reduce_opposes_claims.py::test_the_b_checks_module_layout_pair_reads_as_differing, the run's pair, red at its own assertion on the code before. The other tests pin the pair flagged and unapplied, the rules unchanged, a non-same-fact contradiction still reading contradicts, the review rounds' four real contradictions never said again nor applied, the mark kept in pack.json, a non-opposing rewording still said again, and the run's other pair reading differs.

Agreed. A live run's pack headed a claim that was the same fact as a kept one "contradicts" (run 01M8W1GS), a wrong result an approver acts on; the release reads such a pair as "differs", still flagged and never applied, and leaves the opposition and same-fact rules as they were. The regression test is red at its own assertion on the code before (the heading from the opposition alone); every registered test is red at its own assertion on a one-rule break of the reduce: the code before, contradicts never or always, the same-fact read never, `no` dropped from the lexicon, the mark not read back from pack.json. (The record's first words name the working number, 7.233.00; it is 7.244.00 here.)
