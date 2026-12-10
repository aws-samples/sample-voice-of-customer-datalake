---
item: 7.528.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheDryRun::test_with_the_engineering_agents_only_a_discard_grant_of_defaults_id_is_ready[default]
digest: 61f67f514e718d2f5a2deda726d11c0a81c50f590975065a9cc84d618c00e7bc
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4: a discard with the engineering agents on, the owner's decision 4 of 2026-12-09: its own engineering sweep, its IAM scoped to default's engineering data only (tenet 6).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheDryRun::test_with_the_engineering_agents_only_a_discard_grant_of_defaults_id_is_ready[default]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

Default's own id is compared lower-cased, so the discard grant naming default is refused too.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_discard.py b/voc-datalake/scripts/workspaces/migrate_discard.py
--- a/voc-datalake/scripts/workspaces/migrate_discard.py
+++ b/voc-datalake/scripts/workspaces/migrate_discard.py
@@ -189,7 +189,7 @@
         # then holds its engineering table and that one id (lib/utils/discard-workspace.ts); another id's reaches
         # only that id.
         (ENGINEERING_COPIES, lambda: store.engineering_deployed() and (
-            not job_env(ENGINEERING_TABLE_ENV) or job_env(workspace_deletes.DISCARD_ENGINEERING_ENV) != ws)),
+            not job_env(ENGINEERING_TABLE_ENV) or job_env(workspace_deletes.DISCARD_ENGINEERING_ENV) != ws.lower())),  # voc-eval break
         (DELETE_RUNNING, lambda: (store.delete_job(ws) or {}).get('status') in _UNFINISHED),
     )
     return next((reason for reason, stands in checks if stands()), None), ws
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:191: in test_with_the_engineering_agents_only_a_discard_grant_of_defaults_id_is_ready
E   AssertionError: assert ('refused', '...es_unreached') == ('ready', None)
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheDryRun::test_with_the_engineering_agents_only_a_discard_grant_of_defaults_id_is_ready[default]
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `migrate_discard.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** With the engineering agents only a discard grant of defaults id is ready.
- **Real path.** The real discard script (scripts/workspaces/migrate_discard.py), its store faked at its own Store interface or run against moto as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (default's own id is compared lower-cased, so the discard grant naming default is refused too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.528.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
