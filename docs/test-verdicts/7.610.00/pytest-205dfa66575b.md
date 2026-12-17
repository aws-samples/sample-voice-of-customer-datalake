---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rollback_with_voc_projects_ttl_off_goes_on[apply]
digest: feba9ef395ca9174e4e4302148cc5140f454c4f9b2ff93d0f42279b4162def09
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rollback_with_voc_projects_ttl_off_goes_on[apply]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

the rollback refuses on the TTL In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -262,1 +262,3 @@
-    shown.update(undo_warning(store, checked))
+    if cutover.ttl_refusal(store) is not None:
+        return report(**cutover.ttl_refusal(store), **shown)
+    shown.update(undo_warning(store, checked))
```

## Red

```
___________ test_a_rollback_with_voc_projects_ttl_off_goes_on[apply] ___________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:736: in test_a_rollback_with_voc_projects_ttl_off_goes_on
    assert (report.get('status'), report.get('outcome')) == (
E   AssertionError: {'status': 'refused', 'step': 'rollback', 'applied': True, 'checked_at': '2026-12-07T20:00:00+00:00', ...}
E   assert ('refused', None) == ('ready', 'rolled_back')
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rollback_with_voc_projects_ttl_off_goes_on[apply]
============================== 1 failed in 1.86s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rollback_with_voc_projects_ttl_off_goes_on[apply]
============================== 1 passed in 1.82s ===============================
```

```
============================== 1 passed in 1.84s ===============================
```

```
============================== 1 passed in 1.77s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the rollback refuses on the TTL).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: {'status': 'refused', 'step': 'rollback', 'applied': True, 'checked_at': '2026-12-07T20:00:00+00:00', ...})
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
