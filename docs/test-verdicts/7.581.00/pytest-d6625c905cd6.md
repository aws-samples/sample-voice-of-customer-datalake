---
item: 7.581.00
test: voc-datalake/lambda/shared/test/test_migration_mark_branch.py::test_a_skips_reason_and_words_name_the_move_or_else_the_freeze[moved]
digest: 454e382731c49489c2edd516b2f1d6ec1609f93b794ff0b90397bab677bf3965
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_mark_branch.py::test_a_skips_reason_and_words_name_the_move_or_else_the_freeze[moved]'
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

The skip's words no longer name the move for 'moved'. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/migration_mark.py
+++ b/voc-datalake/lambda/shared/migration_mark.py
@@ -139,1 +139,1 @@
-    return 'the deployment moved into default' if closed == 'moved' else "the migration's freeze is set"
+    return "the migration's freeze is set"  # voc-eval2 break
```

## Red

```
____ test_a_skips_reason_and_words_name_the_move_or_else_the_freeze[moved] _____
<scratch>/voc-datalake/lambda/shared/test/test_migration_mark_branch.py:108: in test_a_skips_reason_and_words_name_the_move_or_else_the_freeze
    assert (branch_skip(closed), branch_closed_because(closed)) == (skip, because)
E   assert ('deployment_...reeze is set') == ('deployment_...into default')
E     
E     At index 1 diff: "the migration's freeze is set" != 'the deployment moved into default'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_mark_branch.py::test_a_skips_reason_and_words_name_the_move_or_else_the_freeze[moved]
============================== 1 failed in 0.91s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_mark_branch.py::test_a_skips_reason_and_words_name_the_move_or_else_the_freeze[moved]
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.83s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (migration_mark.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (a break of the rule) it fails at its own assertion: The tuple assert fails: ('deployment_moved', "the migration's freeze is set") != ('deployment_moved', 'the deployment moved into default').
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
