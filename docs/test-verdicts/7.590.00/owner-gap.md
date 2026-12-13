---
item: 7.590.00
change: exemption e2e live-only b511f1d68545
layer: e2e
approved: 2026-12-12T13:06:00Z
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

The owner, 2026-12-12 13:06 UTC: "approve slice C's and 3g3-c's live-only e2e gaps ahead of time, same terms, where an evaluator finds them live-only". 7.590.00 is 3g3-c's slice 3, the engineering agents in default after the move. voc-eval reviewed its e2e live-only exemption: the routes act in default only once M3's step 7 deploy sets -c engineeringWorkspace to default's id, which no dev mock or e2e fixture does; before it every engineering header is refused as before (the switch-on suite and the mock's workspaces spec). The pre-landing live check showed nothing yet, and could not: step 7 follows M3's run --apply, still refused. Its unit tests are accepted, each red on its own break; the live verdict is M3's staged rehearsal.
