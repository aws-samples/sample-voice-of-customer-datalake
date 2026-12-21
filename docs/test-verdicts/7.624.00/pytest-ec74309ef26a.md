---
item: 7.624.00
test: voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py::TestAFailedSendMovesNoWatermark::test_a_failed_send_moves_none_and_the_next_run_reads_the_review_again
digest: 566b28f8ae05035c584f98c59d375ba3161c0d7e407e2d1791f9febfdea09830
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 24fc181d1
tree: b1fb598e0d0c92e11783e21b446a580cd7d4241f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py::TestAFailedSendMovesNoWatermark::test_a_failed_send_moves_none_and_the_next_run_reads_the_review_again
```



## Break

`or` made `and` (line 756).

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -861,7 +861,7 @@
     def _write_staged_watermarks(self) -> None:
         """The watermarks the run staged, written now that every item it handed on was sent (each in the order it
         was first written); a watermark written after this writes at once."""
-        staged, self._staged_watermarks = self._staged_watermarks or {}, None
+        staged, self._staged_watermarks = self._staged_watermarks and {}, None
         for key, value in staged.items():
             self.set_watermark(key, value)
```

## Red

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py F [100%]
voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py:170: in test_a_failed_send_moves_none_and_the_next_run_reads_the_review_again
E   AssertionError: assert {'last_publis...count': False} == {'last_publis..._count': True}
E     
E     Differing items:
E     {'last_count': False} != {'last_count': True}
E     {'last_run': False} != {'last_run': True}
E     {'last_published_at': False} != {'last_published_at': True}
E     Use -v to get more diff
FAILED voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py::TestAFailedSendMovesNoWatermark::test_a_failed_send_moves_none_and_the_next_run_reads_the_review_again
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `base_ingestor.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

## Reasons

- **Tests the item.** A failed send moves none and the next run reads the review again.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`or` made `and` (line 756)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's parts 1-3; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at 24fc181d1, tree b1fb598e): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
