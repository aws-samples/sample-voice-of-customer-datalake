---
item: 7.539.00
test: voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_row_that_stopped_naming_the_address_after_the_last_try_fails_nothing
digest: 0f1c417b2f3f5683e3160ff24931d9ba98e9668c4081a7e74111caa751a735da
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 3fe4e1720
tree: ce6e795515e61a649f60569b83625ee5d3213a41
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, before M3's first real run (decided 2026-12-10, 7.533.00's Named, not fixed): while M3's freeze row stands and its mark names default, the deployment's erasure by email reaches default's saved review link rows (step 5's review-links route saves each deployment link it routes, whole, for M4's rollback). So no erasure passes them by, whatever the hold does, and a rollback never writes an erased address back from them.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_row_that_stopped_naming_the_address_after_the_last_try_fails_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

the row is counted at each attempt, before its write, not once on success

```diff
diff --git a/voc-datalake/lambda/jobs/retention/saved_links.py b/voc-datalake/lambda/jobs/retention/saved_links.py
--- a/voc-datalake/lambda/jobs/retention/saved_links.py
+++ b/voc-datalake/lambda/jobs/retention/saved_links.py
@@ -133,9 +133,9 @@
             if not found:
                 return
             self._record(record, 'deidentifying')
+            workspaces.count(self._run, COUNTER)  # voc-eval break
             if self._write(key, link, {**link, **found}):
                 self._record(f'{record}#done', 'deidentified')
-                workspaces.count(self._run, COUNTER)
                 return
             current = self._saved(key)
         link = (current or {}).get(SAVED_LINK_ATTRIBUTE)
```

## Red

```
_ test_a_row_that_stopped_naming_the_address_after_the_last_try_fails_nothing __
<scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py:302: in test_a_row_that_stopped_naming_the_address_after_the_last_try_fails_nothing
    assert (table.update_item.call_count, run.get('project_rows_deidentified')) == (3, None)
E   assert (3, 3) == (3, None)
E     
E     At index 1 diff: 3 != None
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_row_that_stopped_naming_the_address_after_the_last_try_fails_nothing
============================== 1 failed in 0.15s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_row_that_stopped_naming_the_address_after_the_last_try_fails_nothing
============================== 1 passed in 0.11s ===============================
```

```
============================== 1 passed in 0.11s ===============================
```

```
============================== 1 passed in 0.11s ===============================
```

## Reasons

- **Tests the item.** A row that stopped naming the address after the last try fails nothing.
- **Real path.** The real retention job (lambda/jobs/retention/saved_links.py and handler.py) against moto's tables, as the erasure by email runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the row is counted at each attempt, before its write, not once on success), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.539.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree ce6e7955 at 3fe4e1720 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 44 (at 3fe4e1720) as 7.539.00, taken for voc-eval/248 (voc-lead's 17:35 split: 7.539.00's moved test_saved_links.py entries): a later carry edited this test's file or its chain, which moved its digest.
