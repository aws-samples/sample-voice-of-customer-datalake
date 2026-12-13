---
item: 7.589.00
change: exemption e2e live-only 6c3b68c78c12
layer: e2e
approved: 2026-12-12T13:06:00Z
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

The owner, 2026-12-12 13:06 UTC: "approve slice C's and 3g3-c's live-only e2e gaps ahead of time, same terms, where an evaluator finds them live-only". 7.589.00 is 3g3-c's engineering data, the erasure's reach into the engineering agents' runs that cite the person (TENETS.md D5; voc-eval2 read the bucket's erasure as 3g3-c's for 7.591.00). voc-eval reviewed its e2e live-only exemption: the reach and M2's objects step's gate run only in voc-retention's worker and the operator's M2 script with -c engineeringAgents=true, which no dev mock or e2e fixture runs. The pre-landing live check showed nothing yet, and could not: no stack runs the engineering agents with the erasure's reach before M3's rehearsal. Its unit tests are accepted, each red on its own break; the live verdict is M3's staged rehearsal.
