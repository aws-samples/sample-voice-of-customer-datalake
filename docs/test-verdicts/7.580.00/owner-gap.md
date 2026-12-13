---
item: 7.580.00
change: exemption e2e live-only ecf43608688a
layer: e2e
approved: 2026-12-12T13:06:00Z
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/248
sha: 8df117e84
tree: 94f71b765b60ff9e8fad610299875966d171cd1f
---

## Reasons

The owner, 2026-12-12 13:06 UTC: "approve slice C's and 3g3-c's live-only e2e gaps ahead of time, same terms, where an evaluator finds them live-only". voc-eval found 7.580.00's e2e layer live-only (exemption.md, ecf43608688a): the frontend's sources, mocks and e2e specs name neither the flag, its variable, the new failure or hold, nor family_forms. The pre-landing live check showed nothing yet, and could not: the erasure's new reach and its fail-closed path run only while a default migrates on a deployed stack, after create-default, with -c migrationDefault deployed or missing. Its 44 unit tests and 5 CDK tests are accepted, each red on its own break.
