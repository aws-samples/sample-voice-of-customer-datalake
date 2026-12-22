---
item: 7.627.00
test: voc-datalake/lambda/api/test/test_avatar_failed_flag.py::test_a_persona_whose_avatar_worker_cannot_start_is_marked
digest: 4da66280a87234dfff28bfe1606facfa2a33ecd69668f0a7dba077a39ebea9ec
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: f4406ff99
tree: 4834896f7203d6b0a305b53bf3974337d20e1c33
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's items: a persona's avatar retries and says when it could not be made, and the document editor opens as the page alone; and 7.626.00's app store gaps closed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_avatar_failed_flag.py::test_a_persona_whose_avatar_worker_cannot_start_is_marked
```



## Break

A persona whose avatar worker could not be started is counted but not marked (7.627.00 (2)'s fix reverted for that path).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -2985,7 +2985,6 @@
                     lambda pid=persona_id, data=persona: _avatar_for(project_id, pid, data, workspace=workspace),
                 )] = item
             except RuntimeError as e:
-                item['avatar_failed'] = True
                 _count_avatar_failure(item['persona_id'], f'could not start a worker: {e}')
 
         for future, item in futures.items():
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_failed_flag.py F                [100%]
voc-datalake/lambda/api/test/test_avatar_failed_flag.py:71: in test_a_persona_whose_avatar_worker_cannot_start_is_marked
E   assert (None, None) == (True, None)
E     
E     At index 0 diff: None != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_avatar_failed_flag.py::test_a_persona_whose_avatar_worker_cannot_start_is_marked
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_failed_flag.py .                [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_failed_flag.py .                [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_failed_flag.py .                [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

## Reasons

- **Tests the item.** A persona whose avatar worker cannot start is marked.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a persona whose avatar worker could not be started is counted but not marked (7.627.00 (2)'s fix reverted for that path)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.627.00 (2)'s (voc-mp-d's fix of the review's avatar failure counted but not marked; voc-lead 12-22 01:02) at 3b39a4b4d with 7.627.00 (2)'s working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.628.00 (at f4406ff99, tree 4834896f): train 7.628.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
