---
item: 7.624.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_set_aside.py::test_a_refused_review_is_set_aside_beside_the_runs_own_errors_and_the_watermarks_move
digest: 0dafd49ffbedf9b6b5c103d911e768adec5738864b671d549a6ccfd4c1fcbb05
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: d66fc1a34
tree: 25887c961b6240a9060217009c6c052f3427e417
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two importer data-loss fixes: the web reviews ingestor keeps a later page's reviews when a page fails, and no ingestor's watermark moves before the reviews it covers are sent.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_set_aside.py::test_a_refused_review_is_set_aside_beside_the_runs_own_errors_and_the_watermarks_move
```



## Break

'{target.name}: blocked by {res' made 'voc-eval' (line 402).

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/handler.py b/voc-datalake/plugins/web_reviews/ingestor/handler.py
--- a/voc-datalake/plugins/web_reviews/ingestor/handler.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/handler.py
@@ -399,7 +399,7 @@
         if result.off_host:
             self._report(f'{target.name}: redirected off-host')
         if result.blocked:
-            self._report(f'{target.name}: blocked by {result.blocked}')
+            self._report(f'voc-eval')
             metrics.add_metric(name='WebReviewsBlocked', unit='Count', value=1)
         yield from self._browser_items(target, result, resume_at)
         self._note_read(target, [self._browser_step_of(result, self._sent - before)], self._sent - before)
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_set_aside.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_set_aside.py:41: in test_a_refused_review_is_set_aside_beside_the_runs_own_errors_and_the_watermarks_move
E   AssertionError: assert ('success', 2, 'voc-eval') == ('success', 2... by DataDome')
E     
E     At index 2 diff: 'voc-eval' != 'Walled: blocked by DataDome'
E     Use -v to get more diff
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_set_aside.py::test_a_refused_review_is_set_aside_beside_the_runs_own_errors_and_the_watermarks_move
========================= 1 failed, 1 warning in 0.26s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_set_aside.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_set_aside.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_set_aside.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

## Reasons

- **Tests the item.** A refused review is set aside beside the runs own errors and the watermarks move.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('{target.name}: blocked by {res' made 'voc-eval' (line 402)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's page-loss fix and parts 1-2 in web_reviews, the merged handler.py; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
