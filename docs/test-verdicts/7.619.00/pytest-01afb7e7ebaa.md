---
item: 7.619.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py::test_every_writer_the_scan_cannot_read_has_its_run_time_test
digest: e22c88f501b1fc7d874bc990f7bbf556fb3e2af5d792030e6754560057729419
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: d127bfa7c
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py::test_every_writer_the_scan_cannot_read_has_its_run_time_test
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
voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py:140: in test_every_writer_the_scan_cannot_read_has_its_run_time_test
E   AssertionError: assert ['lambda/shar...documents.py'] == []
E     
E     Left contains one more item: 'lambda/shared/validation_documents.py'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py::test_every_writer_the_scan_cannot_read_has_its_run_time_test
======================== 1 failed, 1 warning in 12.52s =========================
```

## Green

After `validation_documents.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py .  [100%]
======================== 1 passed, 1 warning in 17.26s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py .  [100%]
======================== 1 passed, 1 warning in 18.28s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_project_fields.py .  [100%]
======================== 1 passed, 1 warning in 15.87s =========================
```

## Reasons

- **Tests the item.** Every writer the scan cannot read has its run time test.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a run-time-tested writer starts storing an attribute the scan can read (an update expression in the module), so it belongs in WRITERS), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's fifth hand-over, 12-20 10:15) at d127bfa7c with 7.619.00's tree.
