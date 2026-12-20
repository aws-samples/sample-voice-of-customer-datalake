---
item: 7.617.00
test: voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py::test_a_persona_and_a_document_past_the_first_page_reach_the_prompt
digest: c492fb0a95563184012c060f97023cbe09306b17f975f0828b7c81bb5eedefbf
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 0e0dec2a1
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py::test_a_persona_and_a_document_past_the_first_page_reach_the_prompt
```



## Break

Only the first page of the project's items is read.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -253,9 +253,9 @@
     pk = project_pk(project_id, workspace=workspace)
     projection = ({'ProjectionExpression': ', '.join(f'#f{i}' for i in range(len(fields))),
                    'ExpressionAttributeNames': {f'#f{i}': name for i, name in enumerate(fields)}} if fields else {})
-    return [row for prefix in sorted(prefixes) for row in iter_query(projects_table, {
+    return [row for prefix in sorted(prefixes) for row in projects_table.query(**{
         'KeyConditionExpression': Key('pk').eq(pk) & Key('sk').begins_with(prefix), 'ConsistentRead': True,
-        **projection})]
+        **projection}).get('Items', [])]  # voc-eval break
 
 
 def _gather_context(
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py F [100%]
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py:52: in test_a_persona_and_a_document_past_the_first_page_reach_the_prompt
E   AssertionError: assert ([], 0) == (['pe1'], 1)
E     
E     At index 0 diff: [] != ['pe1']
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py::test_a_persona_and_a_document_past_the_first_page_reach_the_prompt
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py . [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py . [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

## Reasons

- **Tests the item.** A persona and a document past the first page reach the prompt.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (only the first page of the project's items is read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's 12:44 evidence hand-over, pre-judged GO at 13:1x) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 at 243444ff4 with 7.617.00's tree: voc-mp-d's follow-ups (12-19 21:13) rewrote the code this record's break was in, so the same rule is broken where the code now stands.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
