---
item: 7.586.00
change: exemption e2e live-only f109d9bd7f91
layer: e2e
approved: 2026-12-12T13:06:00Z
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

The owner, 2026-12-12 13:06 UTC: "approve slice C's and 3g3-c's live-only e2e gaps ahead of time, same terms, where an evaluator finds them live-only". voc-eval2 reviewed 7.586.00's e2e live-only exemption (f109d9bd7f91): after the close email to the deployment's aliases is decided for default, which happens only once M3's script writes the mark, and no dev mock or e2e spec runs SES's receipt or the intake queue. The pre-landing live check showed nothing yet, and could not: the routing answers only after the mark, which M3's script alone writes while its run --apply stays refused. Its 27 unit tests are accepted, each red on its own break; the live verdict is M3's staged rehearsal (alias mail landing in default, a malformed mark sending the email to the DLQ).
