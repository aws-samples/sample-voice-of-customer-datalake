---
item: 7.627.00
test: voc-datalake/lambda/api/test/test_avatar_failed_flag.py::test_a_persona_whose_avatar_worker_cannot_start_is_marked
digest: 42d3ba5e5e146fdbb4d9876f2cb6a4075f222e8e4c798ff95599a68b33290901
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 3b39a4b4d
tree: c1c861af27da2cf37a4eabade4265546e1938c0c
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
@@ -2984,7 +2984,6 @@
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
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_failed_flag.py .                [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_failed_flag.py .                [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_failed_flag.py .                [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

## Reasons

- **Tests the item.** A persona whose avatar worker cannot start is marked.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a persona whose avatar worker could not be started is counted but not marked (7.627.00 (2)'s fix reverted for that path)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.627.00 (2)'s (voc-mp-d's fix of the review's avatar failure counted but not marked; voc-lead 12-22 01:02) at 3b39a4b4d with 7.627.00 (2)'s working tree.
