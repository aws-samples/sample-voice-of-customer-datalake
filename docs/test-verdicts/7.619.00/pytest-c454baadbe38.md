---
item: 7.619.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py::test_each_listed_writer_has_its_run_time_tests
digest: cb4bc7fe8e0bf2fe656e10c6b14b8537d2b22c1a1f6e6f18b5ff5d40c101133d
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



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py::test_each_listed_writer_has_its_run_time_tests
```



## Break

A run-time-tested writer starts storing an attribute the scan can read (an update expression in the module), so it belongs in WRITERS.

```diff
diff --git a/voc-datalake/lambda/shared/validation_documents.py b/voc-datalake/lambda/shared/validation_documents.py
--- a/voc-datalake/lambda/shared/validation_documents.py
+++ b/voc-datalake/lambda/shared/validation_documents.py
@@ -21,6 +21,7 @@
 from typing import Any, Final
 
 from shared.feedback_sampling import INPUT_FEEDBACK_IDS_FIELD
+_VOC_EVAL_UPDATE = 'SET voc_eval = :v'  # voc-eval break
 from shared.project_keys import document_keys
 from shared.project_validation import (
     MET,
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py F  [100%]
voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py:161: in test_each_listed_writer_has_its_run_time_tests
E   AssertionError: assert ['lambda/shar...documents.py'] == []
E     
E     Left contains one more item: 'lambda/shared/validation_documents.py'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py::test_each_listed_writer_has_its_run_time_tests
======================== 1 failed, 1 warning in 13.02s =========================
```

## Green

After `validation_documents.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py .  [100%]
======================== 1 passed, 1 warning in 12.65s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py .  [100%]
======================== 1 passed, 1 warning in 12.57s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py .  [100%]
======================== 1 passed, 1 warning in 12.60s =========================
```

## Reasons

- **Tests the item.** Each listed writer has its run time tests.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a run-time-tested writer starts storing an attribute the scan can read (an update expression in the module), so it belongs in WRITERS), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's last hand-over of the series, 12-20 11:09; the renamed guard) at d127bfa7c with 7.619.00's tree, on the old id's own break.
- **Judged again** by voc-eval/248 on voc-lead's train 7.620.00 (at f4e0c9ce3, tree b8f070d4): train 7.620.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
