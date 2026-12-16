---
item: 7.510.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_a_one_digest_record_where_the_caller_names_none_is_refused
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_a_one_digest_record_where_the_caller_names_none_is_refused
```

## Break

(Refitted to the code as it is now, the same rule: a one-digest record where the caller names none taken as the design tools'.) In `voc-datalake/scripts/workspaces/migrate_copy.py`, `if single is None:; raise ValueError('a one-digest record in a step that names no family for it'); found.setdefault(single, set()).add(str(row['digest']))` became `found.setdefault(single or DESIGN_TOOLS, set()).add(str(row['digest']))  # voc-eval3 break`. In my scratch tree at train 36's frozen sha (ec9a1890a, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1126,9 +1126,7 @@
     """A one-digest record's ``digest`` added under ``single``, the family the caller names; a ``ValueError``
     where it names none (a step with no one-digest record, the plugins')."""
     if row.get('digest'):
-        if single is None:
-            raise ValueError('a one-digest record in a step that names no family for it')
-        found.setdefault(single, set()).add(str(row['digest']))
+        found.setdefault(single or DESIGN_TOOLS, set()).add(str(row['digest']))  # voc-eval3 break
 
 
 #: A delta pass's record (the plugins'; ``_copy_credential``'s, the design tools' and the Radar Exa key's): every whole
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py F [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py:31: in test_a_one_digest_record_where_the_caller_names_none_is_refused
E   Failed: DID NOT RAISE ValueError
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py::test_a_one_digest_record_where_the_caller_names_none_is_refused
========================= 1 failed, 1 warning in 0.68s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py . [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py . [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_migration_digests.py . [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A plugins' step has no one-digest record: one there is never filed under some family by default. Real path: M3's delta digests readers (scripts/workspaces/migrate_copy.py migration_digests, put_before, record_key) on the records the test builds; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
