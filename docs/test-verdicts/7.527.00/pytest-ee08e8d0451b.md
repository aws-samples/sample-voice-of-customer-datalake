---
item: 7.527.00
test: voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py::test_a_stalled_delete_at_the_cap_is_said_when_its_resume_is_refused
digest: 5092020bead09c0e6ce44539536adfbe8690b14e50265860b16c8735303c608e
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

3h-M4: the discard's follow-up, the owner's decisions of 2026-12-09 (1 to 3) and its carry's nits.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py::test_a_stalled_delete_at_the_cap_is_said_when_its_resume_is_refused
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

A stalled delete at the resume cap no longer says it needs an operator.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -958,7 +958,7 @@
         raise ConflictError(NOT_RESUMABLE)
     if int(row.get('resumes') or 0) >= MAX_RESUMES:
         # A stalled job (it died without ending failed) is seen here first: said, as the job says its own failure.
-        needs_operator(scope.ws, discard=is_discard(row))
+        pass  # voc-eval3 break
         raise ConflictError(TOO_MANY_RESUMES)
     status = WAITING if row.get('phase') == PHASE_FENCE else RUNNING
     resumed = _update(
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py F [100%]
voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py:43: in test_a_stalled_delete_at_the_cap_is_said_when_its_resume_is_refused
E   assert 0 == 1
E    +  where 0 = len([])
FAILED voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py::test_a_stalled_delete_at_the_cap_is_said_when_its_resume_is_refused
========================= 1 failed, 1 warning in 0.61s =========================
```

## Green

After `workspace_deletes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py . [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py . [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py . [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A stalled delete at the cap is said when its resume is refused.
- **Real path.** The real M4 code the test names (the workspace delete job and its sweeps, the discard script, the reviewed run and the ops alarms), driven as its callers drive it, the AWS calls against moto where it makes any; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a stalled delete at the resume cap no longer says it needs an operator), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.527.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
