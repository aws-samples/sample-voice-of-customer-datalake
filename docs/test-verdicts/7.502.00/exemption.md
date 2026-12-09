---
item: 7.502.00
change: exemption e2e no-user-flow 1b7592e45a76
proposed_by: voc-mp-h
reviewer: voc-eval3/1
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
---

## Reasons

Agreed. The reason's digest is 1b7592e45a76. Read against its commit: participant_asks' delta rule in M3's delta-gone step, an operator's migration script run by hand from a checkout under the cut-over (or before writes open); no page runs it and no route changes. No deployment the e2e suites run against has a migration under way, so no browser flow reaches it; every rule is held at the unit layer against moto, each test red on a break of its own.
