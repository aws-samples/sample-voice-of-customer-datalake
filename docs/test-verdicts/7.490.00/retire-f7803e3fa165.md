---
item: 7.490.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_first_attempts_put_the_deployment_then_dropped_stops_as_gone_never_as_another_writers[plugin]
proposed_by: voc-mp-c/author
reviewer: voc-eval3/1
sha: 90e5b3a68d8607c3c9e5b20ec0a9b52c3b424b4e
tree: 054bc08940babfcf88ac8e2c3c2bfb9d2764de35
---

## Reasons

7.542.00 (the "mirror" decision, 2026-12-10 09:15) deletes a credential the deployment cleared from default while default's copy is the migration's own, so the stop this test pinned is gone by design; its scenario with the new outcome is test_a_first_attempts_put_the_deployment_then_dropped_whole_is_deleted_never_another_writers (test_migrate_copy_delta_mirror.py).

Agreed (voc-eval3/1). Read against 90e5b3a68: 7.542.00 (voc-lead's "mirror") deletes a credential the deployment cleared while default's copy is the migration's own, so the stop the retired test pinned is gone on purpose. Its successor, test_a_first_attempts_put_the_deployment_then_dropped_whole_is_deleted_never_another_writers (7.542.00), is accepted at this sha, red at its own assertion on a break of the new rule.
