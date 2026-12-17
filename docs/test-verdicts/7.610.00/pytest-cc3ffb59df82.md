---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migration_wiring.py::test_run_records_past_the_page_cap_stop_by_their_own_name_never_as_none_recorded
digest: 3397dcffca4a63b4dd8530a2ae3cfaacb1d45141e7d1e3f1fb45d88636dcfe7e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_wiring.py::test_run_records_past_the_page_cap_stop_by_their_own_name_never_as_none_recorded
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

past the cap read as none recorded In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_wiring.py
+++ b/voc-datalake/scripts/workspaces/migration_wiring.py
@@ -94,1 +94,1 @@
-    raise routes.RouteStopped(PLUGIN_PAGE_CAP_REACHED)
+    return None
```

## Red

```
_ test_run_records_past_the_page_cap_stop_by_their_own_name_never_as_none_recorded _
<scratch>/voc-datalake/lambda/shared/test/test_migration_wiring.py:110: in test_run_records_past_the_page_cap_stop_by_their_own_name_never_as_none_recorded
    assert (stopped, table.query.call_count) == ('plugin_page_cap_reached', 3)
E   AssertionError: assert (None, 3) == ('plugin_page_cap_reached', 3)
E     
E     At index 0 diff: None != 'plugin_page_cap_reached'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_wiring.py::test_run_records_past_the_page_cap_stop_by_their_own_name_never_as_none_recorded
============================== 1 failed in 1.68s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_wiring.py::test_run_records_past_the_page_cap_stop_by_their_own_name_never_as_none_recorded
============================== 1 passed in 1.67s ===============================
```

```
============================== 1 passed in 1.67s ===============================
```

```
============================== 1 passed in 1.64s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (past the cap read as none recorded).
- **real_path**: it drives the product's own code (migration_wiring.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert (None, 3) == ('plugin_page_cap_reached', 3))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
