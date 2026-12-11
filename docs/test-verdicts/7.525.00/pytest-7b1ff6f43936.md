---
item: 7.525.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_read_back.py::test_a_read_back_that_saw_the_row_standing_keeps_the_freeze_and_says_so
digest: 692bc59709c9679a1240cc286cdcab0661e4d5df36318a456554562fe9d1829d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3's cut-over, M3-5: the opening (7.525.00), and the three fixes its carries named: its steps in
order (the routes, the counters, the last check, open writes, then the close handed the check's answer), every page
renewing the run's hold, each stop named with its step, an injected step's own reason kept in the run's report and
record, an owner who left default leaving their agents off.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_read_back.py::test_a_read_back_that_saw_the_row_standing_keeps_the_freeze_and_says_so
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Standing said unread. (voc-eval3's break, proven red at this test's own assertion by voc-eval2's run.)

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -793,7 +793,7 @@
         gone = store.freeze_row() is None
     except (ClientError, BotoCoreError):
         return {'freeze_lifted': False, 'freeze_state': FREEZE_UNREAD}
-    return {'freeze_lifted': gone, 'freeze_state': FREEZE_GONE if gone else FREEZE_STANDING}
+    return {'freeze_lifted': gone, 'freeze_state': FREEZE_GONE if gone else 'unread'}
 
 
 def hold_max_valid(hold_max_seconds: int) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_read_back.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_read_back.py:58: in test_a_read_back_that_saw_the_row_standing_keeps_the_freeze_and_says_so
E   AssertionError: assert ('unread', False, 'marked') == ('standing', False, 'marked')
E     
E     At index 0 diff: 'unread' != 'standing'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_read_back.py::test_a_read_back_that_saw_the_row_standing_keeps_the_freeze_and_says_so
========================= 1 failed, 1 warning in 0.63s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_read_back.py .      [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_read_back.py .      [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_read_back.py .      [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the test's own assertions, as it names its rule: a read back that saw the row standing keeps the freeze and says so.
- **real_path**: the cut-over's own opening (`scripts/workspaces/migrate_opening.py`, `migrate_cutover.py`) and its steps, on its injected stand-ins or moto as each test runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.525.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
