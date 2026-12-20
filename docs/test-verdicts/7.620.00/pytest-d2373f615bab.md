---
item: 7.620.00
test: voc-datalake/lambda/jobs/document_merger/test/test_merge_job_workspace.py::test_a_stored_feedback_list_past_its_cap_is_refused_before_the_read
digest: 1807bb4d9bcbaa864cecdf2cc7a7a55170ff4193b42e34b0e2fb82fb76118bda
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: f4e0c9ce3
tree: b8f070d43c753a7af2898e05808b7bf7613ad676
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
@@ -113,7 +113,7 @@
     """The customer-feedback prompt block (None when no feedback) and the reviews in it, in prompt order, from
     ``workspace``'s feedback window (the deployment's for None). Its lists are checked as the merge route checks them
     (7.620.00), so a config stored before that is too."""
-    lists = validated_feedback_lists(merge_config)
+    lists = {k: merge_config[k] for k in ('feedback_sources', 'feedback_categories') if k in merge_config}  # voc-eval break
     feedback_items = query_feedback_by_date(
         feedback_table,
         days=merge_config.get('days', 30),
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
========================= 1 passed, 1 warning in 0.29s =========================
```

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

## Reasons

- **Tests the item.** A stored feedback list past its cap is refused before the read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the merger takes its stored feedback lists unchecked), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.620.00's (voc-mp-d's hand-overs, 12-20 12:48 to 18:37) at f4e0c9ce3 with 7.620.00's tree.
