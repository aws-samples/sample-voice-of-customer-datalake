---
item: 7.625.00
test: voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestAppReviewsParts::test_the_count_rides_the_continuation_and_comes_back
digest: b7dbc70ce79ffd806b2f88538eef773ae98a2e59ac477639caad582525018f39
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestAppReviewsParts::test_the_count_rides_the_continuation_and_comes_back
```



## Break

`not in` made `in` (line 103).

```diff
diff --git a/voc-datalake/plugins/_shared/app_reviews_parts.py b/voc-datalake/plugins/_shared/app_reviews_parts.py
--- a/voc-datalake/plugins/_shared/app_reviews_parts.py
+++ b/voc-datalake/plugins/_shared/app_reviews_parts.py
@@ -100,7 +100,7 @@
     Raises ``InvalidContinuationError`` for a malformed ``continuation``: running
     every app instead would silently repeat the parts already done.
     """
-    if not isinstance(event, dict) or CONTINUATION_KEY not in event:
+    if not isinstance(event, dict) or CONTINUATION_KEY in event:
         return Carried()
     try:
         state = Continuation.model_validate(event[CONTINUATION_KEY])
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_set_aside_lines.py F              [100%]
voc-datalake/plugins/_shared/test/test_set_aside_lines.py:42: in test_the_count_rides_the_continuation_and_comes_back
E   AssertionError: assert 0 == 5
E    +  where 0 = Carried(items_found=0, warnings=(), part=1, apps=(), set_aside_unlisted=0).set_aside_unlisted
E    +    where Carried(items_found=0, warnings=(), part=1, apps=(), set_aside_unlisted=0) = <function parse_continuation at 0xfcea168e4930>({'continuation': {'apps': [{'app_id': 'a1', 'name': 'App'}], 'items_found': 1, 'warnings': ['w'], 'part': 2, ...}})
E    +      where <function parse_continuation at 0xfcea168e4930> = parts.parse_continuation
FAILED voc-datalake/plugins/_shared/test/test_set_aside_lines.py::TestAppReviewsParts::test_the_count_rides_the_continuation_and_comes_back
========================= 1 failed, 1 warning in 0.12s =========================
```

## Green

After `app_reviews_parts.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_set_aside_lines.py .              [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_set_aside_lines.py .              [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_set_aside_lines.py .              [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

## Reasons

- **Tests the item.** The count rides the continuation and comes back.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`not in` made `in` (line 103)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part B; voc-lead 12-21 15:31) at 956c28fc7 with 7.625.00's working tree.
