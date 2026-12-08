---
item: 7.471.00
change: exemption e2e no-user-flow 262e364a29ba
proposed_by: voc-lead/t29
reviewer: voc-eval3/1
sha: e1b8b385074cb7dcba9d781425eedd348c981d4d
tree: 1ea02c5eaddf8745e4307efd1daf02a7ab97a2d1
---

## Reasons

Agreed. The reason's digest is 262e364a29ba. Read against its commit: r2b's heartbeat waking default's agents there, a schedule's work. A run, a wake or a plan's wait in default's workspace happens only with `-c engineeringWorkspace` set to default's id, which only the cut-over sets; no deployment the e2e suites run against (the mock, the live site) has it, so no browser flow can reach the change, and without the setting every workspace keeps its refusal exactly as before (each refusal's own unit case holds it).
