---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_already_discarded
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

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_discard_script.py::test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_already_discarded
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

A refused discard names its job's status from another field, so it says no status.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_discard.py b/voc-datalake/scripts/workspaces/migrate_discard.py
--- a/voc-datalake/scripts/workspaces/migrate_discard.py
+++ b/voc-datalake/scripts/workspaces/migrate_discard.py
@@ -211,7 +211,7 @@
              ws: str | None) -> dict[str, Any]:
     """A refusal's report; an earlier discard's names its job's status (what to do next: wait, or resume it)."""
     job = store.delete_job(ws) if reason == DISCARDED and ws is not None else None
-    return report(m1.REFUSED, reason=reason, workspace_id=ws, **({'job_status': job.get('status')} if job else {}))
+    return report(m1.REFUSED, reason=reason, workspace_id=ws, **({'job_status': job.get('state')} if job else {}))  # voc-eval break
 
 
 def dry_run_step(store: Store, now: Callable[[], datetime]) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:422: in test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_already_discarded
E   AssertionError: assert ('refused', '...carded', None) == ('refused', '...d', 'waiting')
E     
E     At index 2 diff: None != 'waiting'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_already_discarded
========================= 1 failed, 1 warning in 0.73s =========================
```

## Green

After `migrate_discard.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** On moto a second apply of the same review is refused default is already discarded.
- **Real path.** The real discard script (scripts/workspaces/migrate_discard.py), its store faked at its own Store interface or run against moto as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a refused discard names its job's status from another field, so it says no status), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.518.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
