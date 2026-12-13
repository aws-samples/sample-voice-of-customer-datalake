---
item: 7.581.00
test: voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_the_handler_reads_the_freeze_from_voc_workspaces
digest: df3372d9aa8731b5c7fc5531a88304142aa733ab31d11206d5a37ab9ee2dd59c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_the_handler_reads_the_freeze_from_voc_workspaces
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

The wired rollup counts as frozen only when a mark stands beside the freeze, so a freeze alone no longer leaves the row. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/cost_rollup/handler.py
+++ b/voc-datalake/lambda/jobs/cost_rollup/handler.py
@@ -404,1 +404,1 @@
-                  frozen=lambda: deployment_frozen(workspaces), remaining=remaining)
+                  frozen=lambda: deployment_frozen(workspaces) and getattr(__import__('shared.migration_mark', fromlist=['marked_workspace']), 'marked_workspace')(workspaces) is not None, remaining=remaining)  # voc-eval2 break
```

## Red

```
____________ test_the_handler_reads_the_freeze_from_voc_workspaces _____________
<scratch>/voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py:91: in test_the_handler_reads_the_freeze_from_voc_workspaces
    assert rollup.frozen() is True
E   AssertionError: assert False is True
E    +  where False = <function _rollup.<locals>.<lambda> at 0xe709b20adc70>()
E    +    where <function _rollup.<locals>.<lambda> at 0xe709b20adc70> = Rollup(logs=<MagicMock name='_logs_client()' id='254028827356400'>, aggregates=dynamodb.Table(name='test-aggregates'),...=240.0, remaining=<function test_the_handler_reads_the_freeze_from_voc_workspaces.<locals>.<lambda> at 0xe709b20e3950>).frozen
FAILED <scratch>/voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_the_handler_reads_the_freeze_from_voc_workspaces
============================== 1 failed in 1.16s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/cost_rollup/test/test_cost_rollup_freeze.py::test_the_handler_reads_the_freeze_from_voc_workspaces
============================== 1 passed in 1.10s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (a break of the rule) it fails at its own assertion: assert rollup.frozen() is True fails with a freeze row and no mark. A freeze with a mark is still True, and with no freeze the mark is never read.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
