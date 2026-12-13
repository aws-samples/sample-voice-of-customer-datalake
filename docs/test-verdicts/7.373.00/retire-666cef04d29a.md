---
item: 7.373.00
change: retire voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_only_the_tick_reads_the_freeze_every_other_event_runs_as_before[empty]
proposed_by: voc-mp-d/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.602.00 (the route split, slice C2) renamed it: its deployment-wide cases now read the freeze, since a deployment-wide run that is not the tick is refused once the deployment moved, so "only the tick reads the freeze" no longer holds. What it pinned is covered by voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_a_workspaces_run_reads_neither_the_freeze_nor_the_mark_and_runs_as_before[workspace-tick] (a workspace run reads neither) and voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_while_frozen_a_deployment_wide_run_runs_as_before_and_the_mark_is_not_read[upload-or-empty] (while frozen a deployment-wide run that is not the tick runs as before), both registered in 7.602.00.
