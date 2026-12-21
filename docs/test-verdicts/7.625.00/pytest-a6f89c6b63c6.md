---
item: 7.625.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py::test_with_no_lost_read_no_lost_count_is_stored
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py::test_with_no_lost_read_no_lost_count_is_stored
```



## Break

The lost count is stored even at zero.

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/resume.py b/voc-datalake/plugins/web_reviews/ingestor/resume.py
--- a/voc-datalake/plugins/web_reviews/ingestor/resume.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/resume.py
@@ -109,7 +109,7 @@
 
 
 #: The cursor's counts, each stored only above zero.
-_COUNTS: Final = frozenset({'failed_runs', 'lost_runs'})
+_COUNTS: Final = frozenset({'failed_runs'})
 
 
 class ResumeStore:
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py:70: in test_with_no_lost_read_no_lost_count_is_stored
E   assert 'lost_runs' not in {'url': 'https://www.trustpilot.com/review/example.com?page=2', 'page': 1, 'reviews': 3, 'failed_runs': 1, ...}
E    +  where {'url': 'https://www.trustpilot.com/review/example.com?page=2', 'page': 1, 'reviews': 3, 'failed_runs': 1, ...} = <function loads at 0xe9a88004dd20>('{"url":"https://www.trustpilot.com/review/example.com?page=2","page":1,"reviews":3,"failed_runs":1,"lost_runs":0}')
E    +    where <function loads at 0xe9a88004dd20> = json.loads
E    +    and   '{"url":"https://www.trustpilot.com/review/example.com?page=2","page":1,"reviews":3,"failed_runs":1,"lost_runs":0}' = saved(ResumeCursor(url='https://www.trustpilot.com/review/example.com?page=2', page=1, reviews=3, failed_runs=1, lost_runs=0))
E    +      where ResumeCursor(url='https://www.trustpilot.com/review/example.com?page=2', page=1, reviews=3, failed_runs=1, lost_runs=0) = ResumeCursor('https://www.trustpilot.com/review/example.com?page=2', 1, 3, 1)
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py::test_with_no_lost_read_no_lost_count_is_stored
========================= 1 failed, 1 warning in 0.26s =========================
```

## Green

After `resume.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

## Reasons

- **Tests the item.** With no lost read no lost count is stored.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the lost count is stored even at zero), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part B, a lost browser read; voc-lead 12-21 15:31) at 956c28fc7 with 7.625.00's working tree.
