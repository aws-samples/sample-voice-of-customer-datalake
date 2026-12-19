---
item: 7.617.00
test: voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py::test_a_persona_and_a_document_past_the_first_page_reach_the_prompt
digest: 946870dec8d3491ca552c80b0be06d60f0f1652eff785fdbf425163676f5b408
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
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
========================= 1 failed, 1 warning in 0.35s =========================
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
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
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
