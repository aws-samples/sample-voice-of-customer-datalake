---
item: 7.618.00
test: voc-datalake/lambda/api/test/test_methodology_reads.py::test_the_queries_run_side_by_side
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_methodology_reads.py::test_the_queries_run_side_by_side
```



## Break

The fan-out is given the prefixes out of their order.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -834,7 +834,7 @@
             'ProjectionExpression': 'sk, document_id, persona_id',
         })
 
-    return [item for rows in ordered_map(under, METHODOLOGY_PREFIXES) for item in rows]
+    return [item for rows in ordered_map(under, tuple(reversed(METHODOLOGY_PREFIXES))) for item in rows]  # voc-eval break
 
 
 def _started_job(
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_methodology_reads.py F                 [100%]
voc-datalake/lambda/api/test/test_methodology_reads.py:49: in test_the_queries_run_side_by_side
E   AssertionError: assert ['RESEARCH#',...ONA#', 'DOC#'] == ['DOC#', 'PER..., 'RESEARCH#']
E     
E     At index 0 diff: 'RESEARCH#' != 'DOC#'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_methodology_reads.py::test_the_queries_run_side_by_side
========================= 1 failed, 1 warning in 0.70s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_methodology_reads.py .                 [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_methodology_reads.py .                 [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_methodology_reads.py .                 [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

## Reasons

- **Tests the item.** The queries run side by side.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the fan-out is given the prefixes out of their order), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.618.00's (voc-mp-d's follow-ups, 12-19 23:40 to 12-20 04:27) at 0e0dec2a1 with 7.618.00's tree.
