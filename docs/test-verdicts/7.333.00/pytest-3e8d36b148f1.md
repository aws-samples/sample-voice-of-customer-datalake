---
item: 7.333.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_only_the_migrations_own_default_holds_the_slug_with_m1_passing[the-migrations-own]
digest: 66447bde118a3ca3b87f757e2da8a718bc4f1021f3a85d570de73de5ee865331
verdict: ACCEPT
evaluator: voc-eval/231
author: voc-mp-d/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2b of the migration into default: the copy's first step creates default, under the migration lock and after the dry run, in one transaction (its slug guard first, `META` and the listing row `migrating`, backdated to the deployment's first item time, and its audit row; no member); the migration's own default is reused on a rerun, and a slug any other workspace holds refuses before the dry run.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_only_the_migrations_own_default_holds_the_slug_with_m1_passing[the-migrations-own]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

M1 never reads the migration's own default as holding the slug rightly (its creator not checked as the migration).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -365,7 +365,7 @@
 def is_migrations_default(meta: Mapping[str, Any] | None) -> bool:
     """A workspace M2's create-default made (scripts/workspaces/migrate_copy.py): ``migrating`` and created by the
     migration; a workspace an admin made never is (its ``created_by`` is a sub)."""
-    return meta is not None and meta.get('status') == MIGRATING and meta.get('created_by') == MIGRATION_ACTOR
+    return meta is not None and meta.get('status') == MIGRATING and meta.get('created_by') != MIGRATION_ACTOR
 
 
 def default_slug_check(readers: Readers, judged: bool) -> Check:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:890: in test_only_the_migrations_own_default_holds_the_slug_with_m1_passing
E   AssertionError: assert (False, ['ws_...2Y4A5B6C7D8']) == (True, ['ws_0...2Y4A5B6C7D8'])
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_only_the_migrations_own_default_holds_the_slug_with_m1_passing[the-migrations-own]
========================= 1 failed, 1 warning in 0.87s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 1.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Only the migrations own default holds the slug with m1 passing.
- **Real path.** The real copy script (`scripts/workspaces/migrate_copy.py`), the dry run and `shared/platform_workspaces.py` over moto tables and the suite's fake store; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (m1 never reads the migration's own default as holding the slug rightly (its creator not checked as the migration)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.333.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
