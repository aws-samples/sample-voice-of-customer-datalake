---
item: 7.581.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_a_mark_that_cannot_be_read_fails_the_run_after_the_fan_out
digest: cd52ac45421527742488abc7646b75401d3737dc2c747e4db0a8d2ed334232ed
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 11802946e7cd315e53cf9590c7c39af2622ad15f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice C1 (7.581.00, voc-mp-d's working 7.598.00; docs/multi-workspace.md (e4), "The scheduled jobs"): after the cut-over's mark, every scheduled job leaves the deployment's branch, not only while frozen (the ingestion ticks, Radar, the memory scanner and retention, the brief dispatch, the heartbeat, the adoption rollup), through `shared/migration_mark.deployment_branch_closed` (the freeze, then the mark, uncached; any mark row is moved; a failed read raises); each role reads the mark; the cost rollup reads the freeze alone and keeps writing `DEPLOYMENT#COST`; the heartbeat's default pass runs only in the workspace the mark names.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_a_mark_that_cannot_be_read_fails_the_run_after_the_fan_out
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

A mark read that fails is swallowed and the deployment's scan is skipped quietly instead of failing the run. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/radar_scan/handler.py
+++ b/voc-datalake/lambda/jobs/radar_scan/handler.py
@@ -236,1 +236,5 @@
-    return deployment_branch_closed(_tables(WORKSPACES_TABLE)[0], read_freeze=deployment_frozen)
+    try:  # voc-eval2 break
+        return deployment_branch_closed(_tables(WORKSPACES_TABLE)[0], read_freeze=deployment_frozen)
+    except Exception:  # voc-eval2 break
+        deployment_frozen(_tables(WORKSPACES_TABLE)[0])  # voc-eval2 break
+        return 'frozen'  # voc-eval2 break
```

## Red

```
_______ test_a_mark_that_cannot_be_read_fails_the_run_after_the_fan_out ________
<scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py:105: in test_a_mark_that_cannot_be_read_fails_the_run_after_the_fan_out
    pytest.raises(ClientError, match='ThrottlingException'):
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ClientError
FAILED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_a_mark_that_cannot_be_read_fails_the_run_after_the_fan_out
============================== 1 failed in 1.20s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_freeze.py::test_a_mark_that_cannot_be_read_fails_the_run_after_the_fan_out
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (a break of the rule) it fails at its own assertion: with pytest.raises(ClientError, match='ThrottlingException') fails with DID NOT RAISE: a skipped outcome is returned. A failing freeze read still raises.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
