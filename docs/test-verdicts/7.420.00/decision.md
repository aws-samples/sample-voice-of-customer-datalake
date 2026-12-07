---
item: 7.420.00
change: kind feature -> plumbing
proposed_by: voc-mp-e/conductor-pin
reviewer: voc-eval/247
sha: e88ced591
tree: 0fc45ed88e3e8dd0c2ea1b9f44ce6327797b0090
---

## Reasons

Tests only, no behaviour change: one new test file, test_conductor_run_claims_pin.py, pins that the conductor's pin resolve and verify build an agent run's claims with no workspace while the runtime refuses a run state naming one, the facts migrate_default.py's blocker clause "the agents' runs until 3g3-r" stands on (7.391.00's review, voc-eval's should-fix). No product file, route, data or stack changes; the version and the CHANGELOG move. Pinned at the unit layer by that test, red when the conductor's resolve names the run's workspace.

Agreed (voc-eval, an independent session). Tests only: one new test file (test_conductor_run_claims_pin.py) and the version; no product file, route, data or stack changes. It pins the facts migrate_default.py's blocker clause "the agents' runs until 3g3-r" stands on (the conductor's pin resolve and verify name no workspace, the runtime refuses a run naming one), and is red at its own assertion when the conductor's resolve names the run's workspace.
