---
item: 7.617.00
test: voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py::test_a_document_grounded_in_a_persona_found_on_a_later_page_goes_on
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

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py::test_a_document_grounded_in_a_persona_found_on_a_later_page_goes_on
```



## Break

Only the first page of each prefix's rows is read.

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
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py:83: in _went_on
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py:76: in _chain_inputs
voc-datalake/lambda/jobs/document_generator/handler.py:217: in _chain_inputs
E   shared.exceptions.ValidationError: No feedback data found for the given filters: import reviews first, or ground the document in personas or documents too
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py:122: in test_a_document_grounded_in_a_persona_found_on_a_later_page_goes_on
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py:85: in _went_on
E   Failed: refused: No feedback data found for the given filters: import reviews first, or ground the document in personas or documents too
FAILED voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py::test_a_document_grounded_in_a_persona_found_on_a_later_page_goes_on
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py . [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py . [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

## Reasons

- **Tests the item.** A document grounded in a persona found on a later page goes on.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (only the first page of each prefix's rows is read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's follow-ups, 12-19 21:13) at 243444ff4 with 7.617.00's tree.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's follow-ups, 12-19 21:13) at 243444ff4 with 7.617.00's tree.
