---
item: 7.627.00
test: voc-datalake/lambda/api/test/test_avatar_failed_flag.py::test_a_regenerate_that_makes_the_avatar_removes_the_stored_mark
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_avatar_failed_flag.py::test_a_regenerate_that_makes_the_avatar_removes_the_stored_mark
```



## Break

A regenerate that makes the avatar keeps the stored avatar_failed mark, so the persona still says its avatar could not be made.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -4174,7 +4174,7 @@
     projects_table.update_item(
         Key={'pk': project_pk(project_id, workspace=workspace), 'sk': f'PERSONA#{persona_id}'},
         # (an avatar made: the persona no longer says it could not be)
-        UpdateExpression='SET avatar_url = :url, avatar_prompt = :prompt, updated_at = :now REMOVE avatar_failed',
+        UpdateExpression='SET avatar_url = :url, avatar_prompt = :prompt, updated_at = :now',
         ConditionExpression='attribute_exists(pk) AND attribute_exists(sk)',
         ExpressionAttributeValues={
             ':url': avatar_result['avatar_url'],
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_failed_flag.py F                [100%]
voc-datalake/lambda/api/test/test_avatar_failed_flag.py:100: in test_a_regenerate_that_makes_the_avatar_removes_the_stored_mark
E   AssertionError: assert (True, 's3://...a_1/new.jpeg') == (False, 's3:/...a_1/new.jpeg')
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_avatar_failed_flag.py::test_a_regenerate_that_makes_the_avatar_removes_the_stored_mark
========================= 1 failed, 1 warning in 0.69s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_failed_flag.py .                [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_failed_flag.py .                [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_avatar_failed_flag.py .                [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

## Reasons

- **Tests the item.** A regenerate that makes the avatar removes the stored mark.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a regenerate that makes the avatar keeps the stored avatar_failed mark, so the persona still says its avatar could not be made), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.627.00 (2)'s (voc-mp-d's fix of the review's avatar failure counted but not marked; voc-lead 12-22 01:02) at 3b39a4b4d with 7.627.00 (2)'s working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.628.00 (at f4406ff99, tree 4834896f): train 7.628.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
