---
item: 7.621.00
test: voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py::test_a_stored_window_is_read_bounded[absent]
digest: 6a485858d69ed26775eb3a4624a4e9556ab421f1b412bb4c4a68eaa94268a82e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 4fc16f564
tree: c39796937b13fbc52240bf0dc0143ca38f218ba5
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A merge's feedback window is checked where it is asked for and where the merger reads it, as a document's is.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py::test_a_stored_window_is_read_bounded[absent]'
```



## Break

The merger reads its stored window unbounded.

```diff
diff --git a/voc-datalake/lambda/jobs/document_merger/handler.py b/voc-datalake/lambda/jobs/document_merger/handler.py
--- a/voc-datalake/lambda/jobs/document_merger/handler.py
+++ b/voc-datalake/lambda/jobs/document_merger/handler.py
@@ -118,7 +118,7 @@
     lists = validated_feedback_lists(merge_config)
     feedback_items = query_feedback_by_date(
         feedback_table,
-        days=validate_days(merge_config.get('days'), default=DOCUMENT_FEEDBACK_DAYS),
+        days=merge_config.get('days'),  # voc-eval break
         sources=lists.get('feedback_sources') or None,
         categories=lists.get('feedback_categories') or None,
         limit=100,
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py F [100%]
voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py:135: in test_a_stored_window_is_read_bounded
E   assert None == 30
FAILED voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py::test_a_stored_window_is_read_bounded[absent]
========================= 1 failed, 1 warning in 0.31s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** A stored window is read bounded.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the merger reads its stored window unbounded), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.621.00's (voc-mp-d's merge days fix, 12-20 21:20) at 4fc16f564 with 7.621.00's tree.
