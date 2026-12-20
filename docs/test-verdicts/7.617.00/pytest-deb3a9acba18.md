---
item: 7.617.00
test: voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py::test_the_read_is_the_personas_and_the_documents_alone_consistent_the_documents_projected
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py::test_the_read_is_the_personas_and_the_documents_alone_consistent_the_documents_projected
```



## Break

The documents are read whole, not projected.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -251,7 +251,7 @@
     sections (shared/persona_context.py).
     """
     pk = project_pk(project_id, workspace=workspace)
-    projection = ({'ProjectionExpression': ', '.join(f'#f{i}' for i in range(len(fields))),
+    projection = {} if True else ({'ProjectionExpression': ', '.join(f'#f{i}' for i in range(len(fields))),  # voc-eval break
                    'ExpressionAttributeNames': {f'#f{i}': name for i, name in enumerate(fields)}} if fields else {})
     return [row for prefix in sorted(prefixes) for row in iter_query(projects_table, {
         'KeyConditionExpression': Key('pk').eq(pk) & Key('sk').begins_with(prefix), 'ConsistentRead': True,
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py F [100%]
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py:63: in test_the_read_is_the_personas_and_the_documents_alone_consistent_the_documents_projected
E   AssertionError: assert [('PERSONA#',...#', True, {})] == [('PERSONA#',... 'content'}})]
E     
E     At index 1 diff: ('DOC#', True, {}) != ('DOC#', True, {'ProjectionExpression': '#f0, #f1, #f2, #f3', 'ExpressionAttributeNames': {'#f0': 'sk', '#f1': 'document_id', '#f2': 'title', '#f3': 'content'}})
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py::test_the_read_is_the_personas_and_the_documents_alone_consistent_the_documents_projected
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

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

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py . [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

## Reasons

- **Tests the item.** The read is the personas and the documents alone consistent the documents projected.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the documents are read whole, not projected), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's follow-ups, 12-19 21:13) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
