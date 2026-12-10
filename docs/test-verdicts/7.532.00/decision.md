---
item: 7.532.00
change: kind feature -> fix
proposed_by: voc-mp-h
reviewer: voc-eval2/1
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
---

## Reasons

7.532.00 fixes two behaviours the reviews of 7.521.00 to 7.524.00 found wrong in M3's delta-gone step (a pins rule that depended on the copy steps' order; a refusal that stayed for every rerun of its freeze); nothing new is offered. Its regression tests of the two fixes fail on 7.531.00's migrate_copy.py and pass after; its routing test is coverage of an order the steps already had.

Agreed by voc-eval2/1 at train 39 (b00a9ee68, tree ce31f891). It corrects two behaviours of M3's delta-gone step
that the reviews of 7.521.00 to 7.524.00 found wrong:
- the pins rule read default's copy alone, so its answer depended on whether the pins' copy step had run;
- a refused judgement stayed refused for every rerun of its freeze.
Nothing new is offered. The test: with the fix's own `migrate_copy.py` change reverted (refitted to the freeze: 7.535.00's
`RUN_FIELDS` entry kept, and a comment the landing reworded left out), five of its six registered tests are red at their
own assertion, then green 3/3. The sixth, the routing test, is green on the reverted code: as the decision says, it
covers an order the steps already had, and it was judged on its own rule. 7.523.00's test of the old pins rule is
retired, reviewed by me at this train, and its replacement is registered under 7.523.00 too. So fix.
