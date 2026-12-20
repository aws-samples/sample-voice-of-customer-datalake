---
item: 7.617.00
test: voc-datalake/lambda/api/test/test_document_feedback_filters.py::test_the_job_reads_what_the_routes_check_read[every-input]
digest: 7722356d3ec1afb39112d4b2b12bbd649b08f38a0f0550bfb19571fdf963fb8d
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

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_document_feedback_filters.py::test_the_job_reads_what_the_routes_check_read[every-input]'
```



## Break

The job's read leaves out the document's categories, which the route's check reads.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -386,7 +386,7 @@
     # The route's pre-check reads these very filters (shared/document_feedback.py): the window bounded, the date
     # basis validated (issue #150) and the starter's scope captured at job start (projects_handler).
     feedback_items = query_feedback_by_date(
-        feedback_table, **document_feedback_query(doc_config), limit=fetch_limit, workspace=workspace,
+        feedback_table, **document_feedback_query({**doc_config, 'feedback_categories': []}), limit=fetch_limit, workspace=workspace,  # voc-eval break
     )
     context, items_used, char_cap_applied = truncate_feedback_context(
         format_feedback_for_llm(feedback_items, load_prompt_labels(_aggregates_table(), workspace=workspace)),
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_document_feedback_filters.py F         [100%]
voc-datalake/lambda/api/test/test_document_feedback_filters.py:50: in test_the_job_reads_what_the_routes_check_read
E   AssertionError: assert {'days': 45, ...s': None, ...} == {'days': 45, ...s': None, ...}
E     
E     Omitting 6 identical items, use -vv to show
E     Differing items:
E     {'categories': []} != {'categories': ['delivery']}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_document_feedback_filters.py::test_the_job_reads_what_the_routes_check_read[every-input]
========================= 1 failed, 1 warning in 0.90s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_document_feedback_filters.py .         [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_document_feedback_filters.py .         [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_document_feedback_filters.py .         [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

## Reasons

- **Tests the item.** The job reads what the routes check read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the job's read leaves out the document's categories, which the route's check reads), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's shared feedback filters, 12-19 19:25) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.620.00 (at f4e0c9ce3, tree b8f070d4): train 7.620.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
