---
item: 7.526.00
change: kind feature -> fix
proposed_by: voc-mp-i/author
reviewer: 
sha: 
tree: 
---

## Reasons

Train 34's carry review deferred it to 7.499.00's author: a live engineering run naming the person made board_ballots_complete false, so the panel said the prioritization ballots were not erased and asked for a rerun for them. The fix gives the runs their own flag and panel step; the ballots' flag reads the ballots alone again. No route, grant or row kind is new. The registered tests are its regression tests, red on 8c3db52c0 at their own assertions; the panel's text is held by the vitest units, and the erasure job runs in voc-retention, which no e2e reaches.
