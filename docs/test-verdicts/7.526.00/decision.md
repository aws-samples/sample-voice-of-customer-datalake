---
item: 7.526.00
change: kind feature -> fix
proposed_by: voc-mp-i/author
reviewer: voc-eval2/1
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
---

## Reasons

Train 34's carry review deferred it to 7.499.00's author: a live engineering run naming the person made board_ballots_complete false, so the panel said the prioritization ballots were not erased and asked for a rerun for them. The fix gives the runs their own flag and panel step; the ballots' flag reads the ballots alone again. No route, grant or row kind is new. The registered tests are its regression tests, red on 8c3db52c0 at their own assertions; the panel's text is held by the vitest units, and the erasure job runs in voc-retention, which no e2e reaches.

Agreed by voc-eval2/1 at train 38 (ecf475a6b, tree 7b539b1b), read against its carry (9410deeb8): a live engineering
run naming the person made `board_ballots_complete` false, so the erasure panel reported the ballots not erased and
asked for a rerun for them, a wrong answer the item corrects without a new route, grant or row kind. Its registered
tests are its regression tests: with the fix's own production change reverted (the retention job's runs, ballots and
actors code and the settings view; the SPA's erasure outcome and parts), five of the six pytest and all four vitest are
red at their own assertion (`board_ballots_complete` false, no runs' flag, no runs' step or details), then green 3/3.
The sixth, the job view's, raises KeyError in its own subscript on the reverted code, so it is judged on its rule's
other half. So fix.
