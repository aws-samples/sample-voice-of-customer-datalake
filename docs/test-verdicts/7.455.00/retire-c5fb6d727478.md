---
item: 7.455.00
change: retire voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_workspaces_edits_write_no_raw_copy_and_queue_no_enrichment_the_deployments_do
proposed_by: voc-mp-g/author
reviewer: voc-eval/248
sha: 418943abe
tree: f3ee30ba10b1e049c94ba42b1178cd2fe9b64d9b
---

## Reasons

B2b-2 (7.493.00) enriches a workspace's requests in that workspace and B2b-3 (7.494.00) keeps their raw copies there, so an edit in a workspace now archives and queues its enrichment in that workspace; its successor is 7.494.00's test_a_workspaces_edits_archive_and_enrich_in_the_workspace (the enrichment's own path: 7.493.00's test_feature_request_enrichment_workspace.py).

Agreed. Read against 47a35cfaa: B2b-2 and B2b-3 (7.493.00, 7.494.00) enrich a workspace's requests and keep their raw copies in that workspace, so an edit there no longer writes no copy and queues nothing: the rule the retired test pinned is reversed on purpose. Its successor, test_a_workspaces_edits_archive_and_enrich_in_the_workspace, is accepted (voc-eval/248), red at its own assertion on a break of the new rule.
