---
item: 7.620.00
test: voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py::test_a_stored_feedback_list_past_its_cap_is_refused_before_the_read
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

A PR/FAQ's and PRD's own feedback lists are capped and checked wherever they are written and read, an AI-draft assist refuses a filters value that is no object, and no unit test sends a request to AW…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py::test_a_stored_feedback_list_past_its_cap_is_refused_before_the_read
```



## Break

The merger takes its stored feedback lists unchecked.

```diff
diff --git a/voc-datalake/lambda/jobs/document_merger/handler.py b/voc-datalake/lambda/jobs/document_merger/handler.py
--- a/voc-datalake/lambda/jobs/document_merger/handler.py
+++ b/voc-datalake/lambda/jobs/document_merger/handler.py
@@ -115,7 +115,7 @@
     ``workspace``'s feedback window (the deployment's for None). Its lists are checked as the merge route checks them
     (7.620.00), so a config stored before that is too; its window is read through ``validate_days`` with the
     documents' default, as a document's generation reads it (7.621.00: the route refuses what this clamps)."""
-    lists = validated_feedback_lists(merge_config)
+    lists = {k: merge_config[k] for k in ('feedback_sources', 'feedback_categories') if k in merge_config}  # voc-eval break
     feedback_items = query_feedback_by_date(
         feedback_table,
         days=validate_days(merge_config.get('days'), default=DOCUMENT_FEEDBACK_DAYS),
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py F [100%]
voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py:121: in test_a_stored_feedback_list_past_its_cap_is_refused_before_the_read
E   Failed: DID NOT RAISE ValidationError
FAILED voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py::test_a_stored_feedback_list_past_its_cap_is_refused_before_the_read
========================= 1 failed, 1 warning in 0.33s =========================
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
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

## Reasons

- **Tests the item.** A stored feedback list past its cap is refused before the read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the merger takes its stored feedback lists unchecked), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.620.00's (voc-mp-d's hand-overs, 12-20 12:48 to 18:37) at f4e0c9ce3 with 7.620.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.621.00 (at 4fc16f564, tree c3979693): train 7.621.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
