---
item: 7.231.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/139
sha: 6e1a0216b
tree: 838dd3a114dd6c92773856a2d5dde51057242d44
---

## Reasons

7.231.00 repairs a false 'contradicts' flag the Mac's b- check of 7.223.00 found (run 01M8V6RFSDHM52JPCK331BA2ZT): tests v6 flagged test layout's refreshed claim as contradicting version 3's, though the two are compatible facts on one subject. The cause: 7.218.00 flags a refreshed claim that is not the same fact as a kept one on a contested subject as contradicting it, opposition cue or not. The regression test is runtime/test/test_engineering_flag_differs.py::test_the_b_checks_test_layout_pair_reads_as_differing, the run's pair, red at its own assertion on the code before ('contradicts'). The other tests pin an opposed pair still contradicting, neither applied, pack.json holding opposed only when false and older flags reading as opposed, the agents' read showing neither, a mixed subject under both headings, a person's edit's flag unchanged, and a kept differing flag still differing; and 7.226.00's two open pins (voc-eval/134): a note's refused count outside its equality, merged when found again, and the stored count read back up to 1000 as numbers.

Agreed. The change repairs a wrong result the Mac's check saw: a refreshed claim compatible with a kept one was flagged as contradicting it. It adds no new capability: the same pairs are still flagged, still never applied, with the same weight; only the heading and the stored flag say which kind of pair it is. The regression test is red at its own first assertion on the code before (HEAD's reduce.py, 6e1a0216b): the differs heading is missing and the pair is shown under "contradicts version 3's claim".
