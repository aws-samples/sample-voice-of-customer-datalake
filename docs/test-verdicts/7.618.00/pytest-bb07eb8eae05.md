---
item: 7.618.00
test: voc-datalake/lambda/api/test/test_methodology_reads.py::test_the_read_is_one_consistent_projected_query_per_artifact_prefix
digest: 937596fef7a4e396cb86039a0fde5edeef6b2971376cab52ba4076f33f78cf9a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_methodology_reads.py::test_the_read_is_one_consistent_projected_query_per_artifact_prefix
```



## Break

`True` made `False` (line 833).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -830,7 +830,7 @@
     def under(prefix: str) -> list[dict]:
         return query_all(table, {
             'KeyConditionExpression': pk & Key('sk').begins_with(prefix),
-            'ConsistentRead': True,
+            'ConsistentRead': False,
             'ProjectionExpression': 'sk, document_id, persona_id',
         })
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_methodology_reads.py F                 [100%]
voc-datalake/lambda/api/test/test_methodology_reads.py:33: in test_the_read_is_one_consistent_projected_query_per_artifact_prefix
E   AssertionError: assert [{'KeyConditi... persona_id'}] == [{'KeyConditi... persona_id'}]
E     
E     At index 0 diff: {'KeyConditionExpression': <boto3.dynamodb.conditions.And object at 0xee35e3efef90>, 'ConsistentRead': False, 'ProjectionExpression': 'sk, document_id, persona_id'} != {'KeyConditionExpression': <boto3.dynamodb.conditions.And object at 0xee35e3f12360>, 'ConsistentRead': True, 'ProjectionExpression': 'sk, document_id, persona_id'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_methodology_reads.py::test_the_read_is_one_consistent_projected_query_per_artifact_prefix
========================= 1 failed, 1 warning in 0.55s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_methodology_reads.py .                 [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_methodology_reads.py .                 [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_methodology_reads.py .                 [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

## Reasons

- **Tests the item.** The read is one consistent projected query per artifact prefix.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`True` made `False` (line 833)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.618.00's (voc-mp-d's follow-ups, 12-19 23:40 to 12-20 04:27) at 0e0dec2a1 with 7.618.00's tree.
