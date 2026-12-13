---
item: 7.581.00
test: voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_once_moved_the_tick_queues_nobody
digest: b3696efac94e2f59a0dfd936df56a34a4d4b64f993ea131f1d1362613df26c8e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_once_moved_the_tick_queues_nobody
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

The skip's reason is put back to always say deployment_frozen, so the move is not named. In the scratch tree:

```diff
--- a/voc-datalake/lambda/briefing/handler.py
+++ b/voc-datalake/lambda/briefing/handler.py
@@ -116,1 +116,1 @@
-        return {'subscribers': 0, 'queued': 0, 'skipped': branch_skip(closed)}
+        return {'subscribers': 0, 'queued': 0, 'skipped': 'deployment_frozen'}  # voc-eval2 break
```

## Red

```
____________________ test_once_moved_the_tick_queues_nobody ____________________
<scratch>/voc-datalake/lambda/briefing/test/test_dispatch_freeze.py:77: in test_once_moved_the_tick_queues_nobody
    assert handler.run_dispatch(NOW) == {'subscribers': 0, 'queued': 0, 'skipped': 'deployment_moved'}
E   AssertionError: assert {'subscribers...yment_frozen'} == {'subscribers...oyment_moved'}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'skipped': 'deployment_frozen'} != {'skipped': 'deployment_moved'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_once_moved_the_tick_queues_nobody
============================== 1 failed in 0.72s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_once_moved_the_tick_queues_nobody
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (C1's own change put back) it fails at its own assertion: assert handler.run_dispatch(NOW) == {..., 'skipped': 'deployment_moved'} fails because it gets 'deployment_frozen'.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
