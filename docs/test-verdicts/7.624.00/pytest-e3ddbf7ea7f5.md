---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py::TestARunThatSendsEverything::test_after_a_failed_run_a_watermark_written_outside_a_run_is_written_at_once
digest: 976306ab80c297000d5d0236505747ca7d490e50114c448b352206c02b87f35d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py::TestARunThatSendsEverything::test_after_a_failed_run_a_watermark_written_outside_a_run_is_written_at_once
```



## Break

The line dropped (line 915).

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -912,7 +912,6 @@
         try:
             for item in self.fetch_new_items():
                 normalized = self.normalize_item(item)
-                items.append(normalized)
                 last_id = item.get("id")
 
                 self._audit("message.ingested", True, {
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py F [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py:152: in test_after_a_failed_run_a_watermark_written_outside_a_run_is_written_at_once
E   Failed: DID NOT RAISE RuntimeError
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py::TestARunThatSendsEverything::test_after_a_failed_run_a_watermark_written_outside_a_run_is_written_at_once
========================= 1 failed, 1 warning in 0.11s =========================
```

## Green

After `base_ingestor.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

## Reasons

- **Tests the item.** After a failed run a watermark written outside a run is written at once.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the line dropped (line 915)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's parts 1-3; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
