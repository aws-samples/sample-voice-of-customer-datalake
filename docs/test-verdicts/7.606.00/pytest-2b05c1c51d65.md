---
item: 7.606.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_the_removed_gap_flag_stops_the_command_line_before_any_read
digest: 480ecc6d1e79656fe80854ff259d06aa129d3e07e86c5312c3e55a01912675e7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's (e4) follow-up (TENETS D5): once the deployment has moved into default, Administration's "Delete all data from a source" still sent the erasure as the deployment's, which the server…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_the_removed_gap_flag_stops_the_command_line_before_any_read
```



## Break

The removed --accept-erasure-panel-gap is accepted again, so a runbook line that still passes it goes on to the reads.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1445,6 +1445,7 @@
 
 def _hold_options(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
     """``run --hold [--hold-max N]`` (7.533.00, step 6)."""
+    parser.add_argument('--accept-erasure-panel-gap', action='store_true')  # voc-eval break
     parser.add_argument('--hold', action='store_true',
                         help="run: end after step 5's routes, the freeze and the mark standing, for resume")
     parser.add_argument('--hold-max', type=int, default=HOLD_MAX_DEFAULT_SECONDS,
```

## Red

```
_______ test_the_removed_gap_flag_stops_the_command_line_before_any_read _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py:225: in test_the_removed_gap_flag_stops_the_command_line_before_any_read
    with pytest.raises(SystemExit) as stopped:
         ^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE SystemExit
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_the_removed_gap_flag_stops_the_command_line_before_any_read
============================== 1 failed in 1.72s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_the_removed_gap_flag_stops_the_command_line_before_any_read
============================== 1 passed in 1.66s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

## Reasons

- **Tests the item.** The removed gap flag stops the command line before any read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the removed --accept-erasure-panel-gap is accepted again, so a runbook line that still passes it goes on to the reads), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
