---
item: 7.510.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_the_plugins_records_read_as_before
digest: 87e7f40c3de48e4fb17da880c981a350dd0c7ce719122bb56270492d3a3f994b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

Train 32's deferred nits on 7.488.00 and 7.489.00: every call of migration_digests names the family a one-digest record belongs to, and record_key's docstring names every step that…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_the_plugins_records_read_as_before
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `for name in ('digests', 'targets'):` became `for name in ('digests',):  # voc-eval3 break`. In my scratch tree at train 36's frozen sha (ec9a1890a, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1113,7 +1113,7 @@
     for a step with no one-digest record (the plugins'), where one is a ``ValueError``, never filed under a family."""
     found: dict[str, set[str]] = {}
     for row in rows:
-        for name in ('digests', 'targets'):
+        for name in ('digests',):  # voc-eval3 break
             for family, digest in (row.get(name) or {}).items():
                 found.setdefault(str(family), set()).add(str(digest))
         for family, digests in (row.get(PUT_BEFORE) or {}).items():
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py F [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py:39: in test_the_plugins_records_read_as_before
E   AssertionError: assert {'github_issu...{'p0', 'p1'})} == {'github_issu...enset({'w1'})}
E     
E     Differing items:
E     {'github_issues': frozenset({'p0', 'p1'})} != {'github_issues': frozenset({'p0', 'p1', 'p2'})}
E     Right contains 1 more item:
E     {'webscraper': frozenset({'w1'})}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_the_plugins_records_read_as_before
========================= 1 failed, 1 warning in 0.66s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py . [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py . [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py . [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_the_plugins_records_read_as_before`: as its name says. Real path: M3's delta digests readers (scripts/workspaces/migrate_copy.py migration_digests, put_before, record_key) on the records the test builds; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
