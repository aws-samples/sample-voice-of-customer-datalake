---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheDryRun::test_the_same_report_hashes_the_same_whatever_its_keys_order
digest: 55bee679ec44a29bb2577b563c23d18a372c2c25b0dc45f334c3ea502b78398e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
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

The test file run on this break; its section, red at its own assertion:

```
__ TestTheDryRun.test_the_same_report_hashes_the_same_whatever_its_keys_order __
voc-datalake/lambda/shared/test/test_reviewed_run.py:73: in test_the_same_report_hashes_the_same_whatever_its_keys_order
    assert one == two
E   AssertionError: assert '7996420c5082...87e4faf600ead' == '6dc562a64833...6040fb22e2610'
E     
E     - 6dc562a648334f16c52676e8e2e16b95567548fdf1d6757fd616040fb22e2610
E     + 7996420c5082b169e4ec80ac6a1faff955bb5456bf12916ba8287e4faf600ead

FAILED voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheDryRun::test_the_same_report_hashes_the_same_whatever_its_keys_order
========================= 1 failed, 68 passed in 1.01s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]

============================== 1 passed in 0.32s ===============================
```

## Reasons

`test_the_same_report_hashes_the_same_whatever_its_keys_order`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
