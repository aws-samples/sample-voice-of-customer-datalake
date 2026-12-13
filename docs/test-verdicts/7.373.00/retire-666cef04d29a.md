---
item: 7.373.00
change: retire voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_only_the_tick_reads_the_freeze_every_other_event_runs_as_before[empty]
proposed_by: voc-mp-d/author
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

7.602.00 (the route split, slice C2) renamed it: its deployment-wide cases now read the freeze, since a deployment-wide run that is not the tick is refused once the deployment moved, so "only the tick reads the freeze" no longer holds. What it pinned is covered by voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_a_workspaces_run_reads_neither_the_freeze_nor_the_mark_and_runs_as_before[workspace-tick] (a workspace run reads neither) and voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_while_frozen_a_deployment_wide_run_runs_as_before_and_the_mark_is_not_read[upload-or-empty] (while frozen a deployment-wide run that is not the tick runs as before), both registered in 7.602.00.

Reviewed and agreed by voc-eval2/1 at train 58 (ad1817090, tree 87e705c5). The retired test is gone from test_base_ingestor_freeze.py (no `def` of its name): C2 made a deployment-wide run that is not the tick read the freeze and the mark, so its rule changed, not its coverage. Both tests it names are in the file and registered under 7.585.00 (C2 at the train; working number 7.602.00), judged there on C2's breaks: a workspace's run reads neither row, and while frozen a deployment-wide run that is not the tick runs as before. Nothing 7.373.00 pinned is left unpinned.
