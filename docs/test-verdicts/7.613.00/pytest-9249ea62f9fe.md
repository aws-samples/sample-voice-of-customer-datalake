---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_the_command_leaves_its_ledger_and_its_own_files_out_of_the_trees_hash
digest: 0b58994f847bf304541b8c486ffbc3a8e1d2ce7a412f4c68866ba18d1351aa5a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 12f9613e8
tree: 8fe7cd1c1358ea4b63c8234135815ab02b17785c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's two of 12-17: an erasure of one person by source id can be started in every workspace, a source with no profile included; and an erasure panel left open across M3's move reads the move ag…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_the_command_leaves_its_ledger_and_its_own_files_out_of_the_trees_hash
```



## Break

The command's ledger and own files are hashed into the tree.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -1171,7 +1171,7 @@
                 tools=tools, region=arguments.region, accepted_credential_files=arguments.accept_credential_files)
     started = datetime.now(UTC).isoformat(timespec='seconds')
     clock = time.monotonic()
-    tree = tree_state(REPOSITORY, skip=(*_written(arguments.out), arguments.ledger))
+    tree = tree_state(REPOSITORY)  # voc-eval break
     head = {'schema': RUN_SCHEMA, 'tree': tree, 'arm': plan.arm, 'bundle': plan.bundle,
             'bundle_sha256': digest, 'old_bundle': f'{OLD_COMMIT}:{OLD_BUNDLE_PATH}' if plan.arm == 'old' else '',
             'models': arguments.models, 'region': arguments.region, 'user': getpass.getuser(),
@@ -1203,7 +1203,7 @@
 
     sessions, left = run(plan, arms.skills, say, written)
     ledger.verify()
-    head['tree_after'] = tree_state(REPOSITORY, skip=(*_written(arguments.out), arguments.ledger))
+    head['tree_after'] = tree_state(REPOSITORY)  # voc-eval break
     written(sessions, left)
     _endings, passed, passed_ran = tally(sessions)
     say(f'{plan.arm}: passed {passed} of the done sessions and {passed_ran} of those ended by the arm '
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:1158: in test_the_command_leaves_its_ledger_and_its_own_files_out_of_the_trees_hash
E   AssertionError: assert ([False, False], '1', '2') == ([True, True], '1', '2')
E     
E     At index 0 diff: [False, False] != [True, True]
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_the_command_leaves_its_ledger_and_its_own_files_out_of_the_trees_hash
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

## Reasons

- **Tests the item.** The command leaves its ledger and its own files out of the trees hash.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the command's ledger and own files are hashed into the tree), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00 (at 12f9613e8, tree 8fe7cd1c): train 7.614.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
