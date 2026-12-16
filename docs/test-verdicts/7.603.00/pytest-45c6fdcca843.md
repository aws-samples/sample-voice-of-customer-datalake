---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_rollback_apply_with_no_region_is_refused_before_any_read
digest: a990fb26f4d916eef8273d7e0573364f8ea1eb889a6432cc767b19c12612b2c3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_rollback_apply_with_no_region_is_refused_before_any_read
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

rollback --apply with no region (None) is no longer refused before any read, so main reads the stacks (never() raises, caught by run_and_report as an error report). In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -486,1 +486,1 @@
-        if options.apply and not aws.region_name:   # by name, before any read (the cut-over's rule)
+        if options.apply and aws.region_name == '':  # voc-eval2 break
```

## Red

```
________ test_rollback_apply_with_no_region_is_refused_before_any_read _________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:677: in test_rollback_apply_with_no_region_is_refused_before_any_read
    assert (report.get('status'), report.get('reason')) == ('refused', 'region_unknown'), report
E   AssertionError: {'status': 'error', 'checked_at': '2026-12-15T12:00:00.480319+00:00', 'region': None, 'stacks': ['VocCoreStack', 'VocIngestionStack', 'VocProcessingStack', 'VocApiStack'], ...}
E   assert ('error', None) == ('refused', 'region_unknown')
E     
E     At index 0 diff: 'error' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_rollback_apply_with_no_region_is_refused_before_any_read
============================== 1 failed in 0.59s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_rollback_apply_with_no_region_is_refused_before_any_read
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (rollback --apply with no region (None) is no longer refused before any read, so main reads the stacks (never() raises, caught by run_and_report as an error report).).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report.get('status'), report.get('reason')) == ('refused', 'region_unknown'), report  (in the test function)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
