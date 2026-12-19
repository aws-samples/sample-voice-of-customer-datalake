---
item: 7.617.00
test: voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py::test_the_read_is_the_personas_and_the_documents_alone_consistent_the_documents_projected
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
========================= 1 failed, 1 warning in 0.37s =========================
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
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_evidence.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

## Reasons

- **Tests the item.** The read is the personas and the documents alone consistent the documents projected.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the documents are read whole, not projected), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's follow-ups, 12-19 21:13) at 243444ff4 with 7.617.00's tree.
