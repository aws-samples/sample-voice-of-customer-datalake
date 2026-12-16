---
item: 7.384.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_the_prefix_option_is_read
digest: 6a45f0d3072c41025e3128b52b37f62e01413a504c26c711ec86ba843e9c5b2d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's plugins step, the last of the review notes of 7.366.00 and 7.367.00: the shared secret's keys are given to their plugins over every plugin the checkout has, so a plugin the deployment's ceili…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_the_prefix_option_is_read
```

## Break

In `scripts/workspaces/migrate_default.py`, `parser.add_argument('--prefix', default='', help="the deployment's stack prefix (as the deploy's deploymentPrefix)")` made `parser.add_argument('--prefix', default='', type=lambda _value: '', help="the deployment's stack prefix (as the deploy's deploymentPrefix)")`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -1266,7 +1266,7 @@
 def add_dry_run_arguments(parser: argparse.ArgumentParser, report_name: str) -> argparse.ArgumentParser:
     """The dry run's flags (M1's command line, and each M2 step's, which runs it first); ``report_name``: the default
     report's name before its time."""
-    parser.add_argument('--prefix', default='', help="the deployment's stack prefix (as the deploy's deploymentPrefix)")
+    parser.add_argument('--prefix', default='', type=lambda _value: '', help="the deployment's stack prefix (as the deploy's deploymentPrefix)")
     parser.add_argument('--report', default=None,
                         help=f'the JSON report (default: ~/voc-migrate-reports/{report_name}-<time>.json)')
     parser.add_argument('--max-pages', type=int, default=MAX_PAGES, help='a Scan page cap (past it: that check refuses)')
```

## Red

```
________________________ test_the_prefix_option_is_read ________________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py:94: in test_the_prefix_option_is_read
    assert script.parse_args(['plugins', '--prefix', 'b']).prefix == 'b'
E   AssertionError: assert '' == 'b'
E     
E     - b
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_the_prefix_option_is_read
============================== 1 failed in 0.55s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_the_prefix_option_is_read
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

## Reasons

What it asserts: test the prefix option is read. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_default.py`, `parser.add_argument('--prefix', default='', help="the deployment's stack prefix (as the deploy's deploymentPrefix)")` made `parser.add_argument('--prefix', default='', type=lambda _value: '', help="the deployment's stack prefix (as the deploy's deploymentPrefix)")`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.384.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.384.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.384.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.384.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
