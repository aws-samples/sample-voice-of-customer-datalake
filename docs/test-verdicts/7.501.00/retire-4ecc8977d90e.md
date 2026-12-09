---
item: 7.501.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_refuses_import_processed_by_name_before_any_read[apply]
proposed_by: voc-mp-h/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.522.00 makes the s3_import ingestor skip every processed/ file a trigger names (only a reprocess imports one), so the delta's copies of the import bucket's archive can no longer import their rows again, and M3's delta now runs import-processed. The rule this test held (the delta refuses import-processed with delta_not_built until that is settled) is replaced on purpose by 7.522.00's five delta tests in test_migrate_copy_s3_prefixes.py: test_the_delta_copies_a_file_archived_since_m2_on_its_own_checkpoint, test_the_deltas_import_processed_dry_run_counts_the_whole_listing_and_writes_nothing, test_the_delta_stops_by_name_on_a_file_archived_to_glacier_since_m2_writing_nothing, test_the_delta_stops_too_on_a_file_m2_copied_once_it_has_turned_glacier and test_the_delta_stops_by_name_on_a_file_archived_again_under_its_name.
