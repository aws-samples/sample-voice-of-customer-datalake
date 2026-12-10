---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheDryRun::test_the_same_report_hashes_the_same_whatever_its_keys_order
digest: 5f7e97d84a5e5f27db8d8c40e5be780884144d26577b82ef409eb02c516adffc
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheDryRun::test_the_same_report_hashes_the_same_whatever_its_keys_order
```

## Break

In `voc-datalake/scripts/workspaces/reviewed_run.py`, `return json.dumps(report, sort_keys=True, indent=2, ensure_ascii=False, default=str).encode('utf-8') + b'\n'` became `return json.dumps(report, sort_keys=False, indent=2, ensure_ascii=False, default=str).encode('utf-8') + b'\n'`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/reviewed_run.py b/voc-datalake/scripts/workspaces/reviewed_run.py
--- a/voc-datalake/scripts/workspaces/reviewed_run.py
+++ b/voc-datalake/scripts/workspaces/reviewed_run.py
@@ -55,7 +55,7 @@
 
 
 def _canonical(report: Mapping[str, Any]) -> bytes:
-    return json.dumps(report, sort_keys=True, indent=2, ensure_ascii=False, default=str).encode('utf-8') + b'\n'
+    return json.dumps(report, sort_keys=False, indent=2, ensure_ascii=False, default=str).encode('utf-8') + b'\n'
 
 
 def report_digest(text: bytes) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py F                   [100%]
voc-datalake/lambda/shared/test/test_reviewed_run.py:73: in test_the_same_report_hashes_the_same_whatever_its_keys_order
E   AssertionError: assert '7996420c5082...87e4faf600ead' == '6dc562a64833...6040fb22e2610'
E     
E     - 6dc562a648334f16c52676e8e2e16b95567548fdf1d6757fd616040fb22e2610
E     + 7996420c5082b169e4ec80ac6a1faff955bb5456bf12916ba8287e4faf600ead
FAILED voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheDryRun::test_the_same_report_hashes_the_same_whatever_its_keys_order
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `reviewed_run.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_the_same_report_hashes_the_same_whatever_its_keys_order`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
