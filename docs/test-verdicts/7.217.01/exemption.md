---
item: 7.217.01
change: exemption all no-behaviour bf353f70b96d
proposed_by: voc-mp-e/author
reviewer: voc-eval/123
sha: e60e59184
tree: 862d772b2e71e1125d6e6933e3c0e0643428151d
---

## Reasons

Agreed. The change is the repository's own tooling: the roadmap gate and the version check. There is no product
code, so no product behaviour for a unit, e2e or regression test to pin, and every layer is honestly empty. The
reason's digest is bf353f70b96d, and it describes the change accurately.

Because this changes the gate itself, I broke each of its new rules in a scratch tree equal to the staged one. I ran
the gate's own suite (scripts/feature_gate/test, with its pytest.ini) on each break. Each break was restored byte for
byte, and the suite is green unbroken.
- **The exact-path skip widened to a prefix**, so a sibling mock-specs2.ts is left out too: red,
  test_the_mock_list_file_is_in_no_digest_a_sibling_is (the sibling not in the digest).
- **The skip removed**, so the list is in every digest: red, that test and test_a_new_mock_spec_name_moves_no_digest
  (the digest moved).
- **mock_specs_problem accepting anything:** red, the three cases of
  test_a_mock_list_file_that_holds_more_than_the_list_is_refused.
- **The stage-0 guard removed**, so a lone stage-2 row counts as staged: red,
  test_cli.py::test_a_lone_unmerged_index_row_is_no_break_file.
- **G5 off** (`from pkg import mod` digests pkg only): red, test_a_module_imported_from_its_package_is_in_the_digest.
- **TOOLING_FILES ignored**, so the stream config is product again: red,
  test_the_stream_suite_s_config_is_in_its_tests_digest and test_product_paths' stream case.
- **A drives file joining no digest:** red, test_register_drives_names_the_files_a_test_runs and
  test_the_files_a_test_drives_are_in_its_digest.
- **The drives shape unchecked:** red, both cases of test_check_refuses_a_drives_field_that_is_not_a_list_of_paths.

**check-version.mjs:** with either lock row dropped (the lock's own version, or its root package's), three of its
specs went red at their assertions. After a byte-identical restore the file was green 3/3, and the step passes on
this tree ("version 7.217.1 matches CHANGELOG.md").

The one registry backfill is 7.205.00's cache isolation test, `drives` the two test files it runs in its subprocess.
That is what the test does, and it moved that test's digest once; I re-recorded it on its own break.
