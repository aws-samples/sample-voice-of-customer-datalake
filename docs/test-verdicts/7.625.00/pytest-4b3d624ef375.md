---
item: 7.625.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py::test_a_lost_count_is_stored_and_read_back
digest: 3745d9313fce7f4348f6d9ec31e8a252b50ab6c4306c47d484ea0068548a6819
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py::test_a_lost_count_is_stored_and_read_back
```



## Break

A stored cursor's lost count is not read back.

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/resume.py b/voc-datalake/plugins/web_reviews/ingestor/resume.py
--- a/voc-datalake/plugins/web_reviews/ingestor/resume.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/resume.py
@@ -67,7 +67,7 @@
         return None
     url, page, reviews = data.get('url'), _count(data.get('page')), _count(data.get('reviews'))
     failed_runs = _count(data.get('failed_runs', 0)) or 0
-    lost_runs = _count(data.get('lost_runs', 0)) or 0
+    lost_runs = 0
     if not isinstance(url, str) or page is None or reviews is None or not same_origin(url, target.url):
         return None
     try:
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py:65: in test_a_lost_count_is_stored_and_read_back
E   AssertionError: assert ({'url': 'htt... lost_runs=0)) == ({'url': 'htt... lost_runs=2))
E     
E     At index 1 diff: ResumeCursor(url='https://www.trustpilot.com/review/example.com?page=2', page=1, reviews=3, failed_runs=1, lost_runs=0) != ResumeCursor(url='https://www.trustpilot.com/review/example.com?page=2', page=1, reviews=3, failed_runs=1, lost_runs=2)
E     Use -v to get more diff
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py::test_a_lost_count_is_stored_and_read_back
========================= 1 failed, 1 warning in 0.26s =========================
```

## Green

After `resume.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py . [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py . [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** A lost count is stored and read back.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a stored cursor's lost count is not read back), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part B, a lost browser read; voc-lead 12-21 15:31) at 956c28fc7 with 7.625.00's working tree.
