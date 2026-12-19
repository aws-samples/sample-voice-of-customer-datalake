---
item: 7.581.00
test: voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_a_mark_that_cannot_be_read_fails_the_tick_and_queues_nobody
digest: d4ce7cc9e66b244072807eef2a12cd44537d2a328da9bf88914b21bc0cf4672b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_a_mark_that_cannot_be_read_fails_the_tick_and_queues_nobody
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

A mark read that fails is read as open, using the freeze alone. In the scratch tree:

```diff
--- a/voc-datalake/lambda/briefing/handler.py
+++ b/voc-datalake/lambda/briefing/handler.py
@@ -130,1 +130,4 @@
-    return deployment_branch_closed(_table(name), read_freeze=deployment_frozen)
+    try:  # voc-eval2 break
+        return deployment_branch_closed(_table(name), read_freeze=deployment_frozen)
+    except Exception:  # voc-eval2 break
+        return 'frozen' if deployment_frozen(_table(name)) else None  # voc-eval2 break
```

## Red

```
_______ test_a_mark_that_cannot_be_read_fails_the_tick_and_queues_nobody _______
<scratch>/voc-datalake/lambda/briefing/test/test_dispatch_freeze.py:86: in test_a_mark_that_cannot_be_read_fails_the_tick_and_queues_nobody
    with patch('shared.migration_mark.consistent_item', side_effect=error) as read, pytest.raises(ClientError):
                                                                                    ^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ClientError
FAILED <scratch>/voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_a_mark_that_cannot_be_read_fails_the_tick_and_queues_nobody
============================== 1 failed in 0.83s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_a_mark_that_cannot_be_read_fails_the_tick_and_queues_nobody
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (a break of the rule) it fails at its own assertion: with pytest.raises(ClientError) fails with DID NOT RAISE: the moto freeze row is absent, so dispatch (a mock) runs. The freeze-failure test still raises from the fallback.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
