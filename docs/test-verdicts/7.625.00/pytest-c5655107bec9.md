---
item: 7.625.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py::test_within_its_cap_each_is_named
digest: de2addaefe10d95e809eea503801057bcb6f7a0fc06d80b8db7135be81d89869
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py::test_within_its_cap_each_is_named
```



## Break

0 made 1 (line 160).

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/handler.py b/voc-datalake/plugins/web_reviews/ingestor/handler.py
--- a/voc-datalake/plugins/web_reviews/ingestor/handler.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/handler.py
@@ -157,7 +157,7 @@
         #: A read stopped by the browser connection closing: the session is replaced once that target is done.
         self._session_lost = False
         #: The items set aside past ``MAX_RUN_ERRORS``: counted on the completed row (``set_aside_lines.listed``).
-        self._set_aside_unlisted = 0
+        self._set_aside_unlisted = 1
         #: The ``auto`` targets' cascades, by watermark prefix (one per target), and the learned records by domain.
         self._cascades: dict[str, Cascade] = {}
         self._records: dict[str, MethodRecord | None] = {}
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py:34: in test_within_its_cap_each_is_named
E   assert ['r0: set asi...e run's log)"] == ['r0: set asi...iews/r2.json']
E     
E     Left contains one more item: "and 1 more set aside (in the run's log)"
E     Use -v to get more diff
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py::test_within_its_cap_each_is_named
========================= 1 failed, 1 warning in 0.29s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

## Reasons

- **Tests the item.** Within its cap each is named.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (0 made 1 (line 160)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part B; voc-lead 12-21 15:31) at 956c28fc7 with 7.625.00's working tree.
