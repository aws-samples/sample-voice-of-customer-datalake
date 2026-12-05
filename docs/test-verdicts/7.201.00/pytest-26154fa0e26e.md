---
item: 7.201.00
test: voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished
digest: 3e89519030ad8888f373c34bc64d9a28570ed37805c5d2e3e64977aa258205fd
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 3a35cad73b128a20ffa7b746ada12ae80d8581e5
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

A retry of a stopped project delete can no longer set a delete another run finished back to `deleting`: the fence's mark refuses a `deleted` META, `_start_project_deletion` then answers the finished META, and `delete_project` takes the finished delete's path with it (its row is the finishing run's, so nothing more is written or swept).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's working tree (voc-mp-m on 6b3037df5, the change unstaged; the `tree` above is that index's, since nothing was staged), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at d2d85fd36, the origin ancestor, as the author asked.

## Break

The fence's mark no longer refuses a finished META (its `#status <> :deleted_status` made always true).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1326,7 +1326,7 @@
                 'REMOVE gsi1pk, gsi1sk'
             ),
             ConditionExpression=('attribute_exists(pk) AND attribute_exists(sk) '
-                                 'AND (attribute_not_exists(#status) OR #status <> :deleted_status)'),
+                                 'AND (attribute_not_exists(#status) OR #status <> :deleted_status OR #status = :deleted_status)'),
             ExpressionAttributeNames={
                 '#deleting': PROJECT_DELETION_ATTRIBUTE,
                 '#status': 'status',
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished ___
voc-datalake/lambda/api/test/test_project_delete_finished_race.py:72: in test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished
    assert (meta['status'], meta['deleted_at'], links.call_count) == ('deleted', '2026-11-20T10:05:00+00:00', 0)
E   AssertionError: assert ('deleting', ...:00+00:00', 1) == ('deleted', '...:00+00:00', 0)
E     
E     At index 0 diff: 'deleting' != 'deleted'
E     Use -v to get more diff
------------------------------ Captured log call -------------------------------
ERROR    aws_lambda_powertools.tracing.tracer:tracer.py:720 Exception received from 'projects.delete_project' method
Traceback (most recent call last):
  File "<home>/workspace/sample-voice-of-customer-datalake/voc-datalake/.venv/lib/python3.15/site-packages/aws_lambda_powertools/tracing/tracer.py", line 712, in decorate
    response = method(*args, **kwargs)
  File "<scratch>/voc-datalake/lambda/api/projects.py", line 1736, in delete_project
    _delete_project_review_links(project_id, project_key, actor, workspace=workspace)
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1176, in __call__
    return self._mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1180, in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "<home>/.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py", line 1241, in _execute_mock_call
    raise effect
RuntimeError: A stopped
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_a_retry_that_stops_after_its_fence_leaves_a_finished_delete_finished
============================== 1 failed in 0.74s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_finished_race.py .      [100%]

============================== 1 passed in 0.68s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_finished_race.py .      [100%]

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_finished_race.py .      [100%]

============================== 1 passed in 0.66s ===============================
```

## Reasons

- **Tests the item.** A retry that read a stopped delete and stops after its fence leaves the delete another run finished meanwhile as that run left it, and never reaches its sweeps.
- **Real path.** The real `delete_project` over the suite's moto projects table, with the other run's finish put between this run's read of META and its fence; the sweeps patched only to stop or count where the test says.
- **Not a tautology.** The expected statuses, times, answers and call counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the mark taking a finished META, it is set back to `deleting` and the sweeps run (line 67).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/77 (the test file was reshaped for jscpd and ruff: one helper for B's finish, no assertion changed): the same break; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
