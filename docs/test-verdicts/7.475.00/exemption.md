---
item: 7.475.00
change: exemption e2e no-user-flow de5b1f0642d6
proposed_by: voc-mp-k/author
reviewer: voc-eval3/1
sha: 5a86bab0ddc4cfd09c32b5a281c021b9e210b09d
tree: ad970e4a9c0aa941b0adb3156d5503f27019bde1
---

## Reasons

Agreed. The reason's digest is de5b1f0642d6. Read against its commit and the staged landing fix: the erasure routes take a whole-source erasure inside a workspace only when its slug is `default` and M2's create-default run record names it (shared/erasure_scope.py `whole_source_in`); the worker runs it only while that default is active, M2's, not migrating and with no freeze row standing (jobs/retention/handler.py `_named_workspace`), and fails it, named, before anything is read otherwise. No deployment the e2e suites run against (the mock, the live site) has a default M2 made, so no browser flow can reach the change; every other workspace keeps its 400 and the deployment's own path is unchanged (each refusal's own unit case holds it, each red on a break of its own).
