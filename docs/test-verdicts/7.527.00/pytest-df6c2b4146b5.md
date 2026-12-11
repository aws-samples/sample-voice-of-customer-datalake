---
item: 7.527.00
test: voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py::test_a_resume_whose_invoke_fails_is_said_only_when_it_was_the_last[the-last]
digest: 12c845bc8f06b7473a44cd9a4c79b256e7909f2fbd3600fd0e18246746d713d0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py::test_a_resume_whose_invoke_fails_is_said_only_when_it_was_the_last[the-last]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

The last resume whose invoke fails no longer says it needs an operator.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -991,7 +991,7 @@
         # The row reads moving since the update above: it ends `failed` again (best effort), so the platform admin
         # can resume at once instead of an hour later, and is told so.
         _fail_unstarted(workspaces, scope.ws, RESUME_FAILED)
-        if int(resumed.get('resumes') or 0) >= MAX_RESUMES:  # the last resume never reached the job
+        if False:  # voc-eval3 break
             needs_operator(scope.ws, discard=is_discard(resumed))
         raise ServiceError(RESUME_FAILED) from error
     logger.info('Workspace delete resumed', extra={'workspace_id': scope.ws})
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py F [100%]
voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py:56: in test_a_resume_whose_invoke_fails_is_said_only_when_it_was_the_last
E   AssertionError: assert 0 == 1
E    +  where 0 = len([])
E    +    where [] = metric_lines('')
E    +      where '' = CaptureResult(out='', err='').out
E    +        where CaptureResult(out='', err='') = readouterr()
E    +          where readouterr = <_pytest.capture.CaptureFixture object at 0xeaa05f45b230>.readouterr
E    +  and   1 = int(True)
FAILED voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py::test_a_resume_whose_invoke_fails_is_said_only_when_it_was_the_last[the-last]
========================= 1 failed, 1 warning in 0.63s =========================
```

## Green

After `workspace_deletes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py . [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py . [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_delete_needs_operator.py . [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A resume whose invoke fails is said only when it was the last.
- **Real path.** The real M4 code the test names (the workspace delete job and its sweeps, the discard script, the reviewed run and the ops alarms), driven as its callers drive it, the AWS calls against moto where it makes any; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the last resume whose invoke fails no longer says it needs an operator), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.527.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.527.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.527.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
