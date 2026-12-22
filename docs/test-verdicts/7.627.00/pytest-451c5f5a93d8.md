---
item: 7.627.00
test: voc-datalake/lambda/api/test/test_avatar_failed_flag.py::test_a_persona_left_without_its_avatar_is_marked[error]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_avatar_failed_flag.py::test_a_persona_left_without_its_avatar_is_marked[error]'
```



## Break

Only a persona whose avatar generation gave no failure at all is marked, so one left without its avatar by an error is not.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -2923,7 +2923,7 @@
     item['avatar_url'] = avatar_result.get('avatar_url')
     item['avatar_prompt'] = avatar_result.get('avatar_prompt')
     failure = avatar_result.get('failure')
-    if not item['avatar_url'] and (failure or {}).get('reason') != 'disabled':
+    if not item['avatar_url'] and failure is None:
         # (7.627.00: the persona says its avatar could not be made and offers Regenerate; avatars switched off is a
         # setting, not a failure)
         item['avatar_failed'] = True
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_failed_flag.py F                [100%]
voc-datalake/lambda/api/test/test_avatar_failed_flag.py:30: in test_a_persona_left_without_its_avatar_is_marked
E   AssertionError: assert None is True
E    +  where None = <built-in method get of dict object at 0xef97193d3ac0>('avatar_failed')
E    +    where <built-in method get of dict object at 0xef97193d3ac0> = {'persona_id': 'p1', 'avatar_url': None, 'avatar_prompt': 'p'}.get
FAILED voc-datalake/lambda/api/test/test_avatar_failed_flag.py::test_a_persona_left_without_its_avatar_is_marked[error]
========================= 1 failed, 1 warning in 0.49s =========================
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
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_failed_flag.py .                [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

## Reasons

- **Tests the item.** A persona left without its avatar is marked.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (only a persona whose avatar generation gave no failure at all is marked, so one left without its avatar by an error is not), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-d's avatars part B, the note; voc-lead 12-21 21:34) at 30e8fe5f7 with 7.627.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 3b39a4b4d, tree c1c861af): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
