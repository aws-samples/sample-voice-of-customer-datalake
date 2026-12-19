---
item: 7.617.00
change: retire voc-datalake/lambda/shared/test/test_agents_on.py::test_nothing_here_ever_deletes_a_row
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
---

## Reasons

W6a renamed it to test_the_heartbeats_calls_never_delete_a_row: the hard delete now releases a workspace's AGENTS_ON row, so 'nothing here ever deletes' no longer holds; the heartbeat's no-delete rule is pinned by the new test, registered under 7.617.00; rejected by voc-eval2
