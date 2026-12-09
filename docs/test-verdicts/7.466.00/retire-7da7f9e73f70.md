---
item: 7.466.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_an_import_run_with_its_ttl_waits_for_its_part_and_one_without_stops
proposed_by: voc-mp-h
reviewer: 
sha: 
tree: 
---

## Reasons

7.486.00 builds import_runs' expiry, so the rule this test pinned (a ttl'd run refused delta_not_built) is gone on purpose; its no-ttl half stands in test_an_import_run_with_its_ttl_expires_and_one_without_stops (7.486.00), and the expiry in 7.486.00's tests.
