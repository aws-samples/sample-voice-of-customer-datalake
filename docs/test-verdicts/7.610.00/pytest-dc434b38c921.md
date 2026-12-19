---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rollback_with_voc_projects_ttl_off_names_it_in_its_report[apply]
digest: f57ffe0426d5605a88d9cefa1f028b55560ad030492299f4653497f07f370588
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rollback_with_voc_projects_ttl_off_names_it_in_its_report[apply]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

The TTL never named In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -243,7 +243,7 @@
     ``cutover.ttl_warning`` and the rollback going on: the undo puts back a link past its ``ttl`` whose copy is still
     there, and counts one ``expired`` only when its copy is really gone, so with the TTL off it leaves an expired
     routing row for the sweep a later redeploy with ``-c enableProjectsTtl=true`` turns on, never an error."""
-    return {} if checked.get(TAIL) else cutover.ttl_warning(store)
+    return {}
 
 
 def rollback_step(store: cutover.Store, m2_store: m2.Store, *, apply: bool, holder: str,
```

## Red

```
___ test_a_rollback_with_voc_projects_ttl_off_names_it_in_its_report[apply] ____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:753: in test_a_rollback_with_voc_projects_ttl_off_names_it_in_its_report
    assert report.get('ttl_warning') == 'projects_ttl_on'
E   AssertionError: assert None == 'projects_ttl_on'
E    +  where None = <built-in method get of dict object at 0xec77b68b5540>('ttl_warning')
E    +    where <built-in method get of dict object at 0xec77b68b5540> = {'status': 'ready', 'step': 'rollback', 'applied': True, 'checked_at': '2026-12-07T20:00:00+00:00', ...}.get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rollback_with_voc_projects_ttl_off_names_it_in_its_report[apply]
============================== 1 failed in 1.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rollback_with_voc_projects_ttl_off_names_it_in_its_report[apply]
============================== 1 passed in 1.75s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the TTL never named).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert None == 'projects_ttl_on')
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
