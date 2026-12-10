---
item: 7.487.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_settings_a_delta_first_copied_and_the_deployment_then_cleared_stop_a_later_delta
proposed_by: voc-mp-c/author
reviewer: voc-eval3/1
sha: 90e5b3a68d8607c3c9e5b20ec0a9b52c3b424b4e
tree: 054bc08940babfcf88ac8e2c3c2bfb9d2764de35
---

## Reasons

7.542.00 (the "mirror" decision, 2026-12-10 09:15) deletes a credential the deployment cleared from default while default's copy is the migration's own, so the stop this test pinned is gone by design; its scenario with the new outcome is test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta (test_migrate_copy_delta_mirror.py).

Agreed (voc-eval3/1). Read against 90e5b3a68: 7.542.00 (voc-lead's "mirror") deletes a credential the deployment cleared while default's copy is the migration's own, so the stop the retired test pinned is gone on purpose. Its successor, test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta (7.542.00), is accepted at this sha, red at its own assertion on a break of the new rule.
