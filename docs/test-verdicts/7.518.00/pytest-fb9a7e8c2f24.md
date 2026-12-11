---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheDryRun::test_the_same_report_hashes_the_same_whatever_its_keys_order
digest: 388a977d96c3463a820c1073830b3c836882c36e2c1856d977838515e864f727
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `reviewed_run.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_the_same_report_hashes_the_same_whatever_its_keys_order`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.518.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.518.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
