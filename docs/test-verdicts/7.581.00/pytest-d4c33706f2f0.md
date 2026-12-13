---
item: 7.581.00
test: voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_skip_reads_the_mark_beside_the_freeze_never_the_freeze_alone[lambda/jobs/radar_scan/handler.py]
digest: f2b6f5cd62630c22c0ef25778f83b9d3508e15596d6d7390391d813a996a90c2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_skip_reads_the_mark_beside_the_freeze_never_the_freeze_alone[lambda/jobs/radar_scan/handler.py]'
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

Radar's tick is put back to reading the freeze alone. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/radar_scan/handler.py
+++ b/voc-datalake/lambda/jobs/radar_scan/handler.py
@@ -236,1 +236,1 @@
-    return deployment_branch_closed(_tables(WORKSPACES_TABLE)[0], read_freeze=deployment_frozen)
+    return deployment_frozen(_tables(WORKSPACES_TABLE)[0])  # voc-eval2 break
```

## Red

```
_ test_each_skip_reads_the_mark_beside_the_freeze_never_the_freeze_alone[lambda/jobs/radar_scan/handler.py] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_skips.py:177: in test_each_skip_reads_the_mark_beside_the_freeze_never_the_freeze_alone
    assert 'deployment_branch_closed' in called
E   AssertionError: assert 'deployment_branch_closed' in {'Budget', 'ConfigurationError', 'ExtractContext', 'ScanSources', 'Table', 'WorkspaceStatusCheck', ...}
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_skip_reads_the_mark_beside_the_freeze_never_the_freeze_alone[lambda/jobs/radar_scan/handler.py]
============================== 1 failed in 0.90s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_skips.py::test_each_skip_reads_the_mark_beside_the_freeze_never_the_freeze_alone[lambda/jobs/radar_scan/handler.py]
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (C1's own change put back) it fails at its own assertion: assert 'deployment_branch_closed' in called fails because the handler's AST no longer calls it.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
