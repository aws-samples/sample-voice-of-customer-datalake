---
item: 7.539.00
test: voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_row_changed_meanwhile_is_written_again_on_its_new_read
digest: 834b1075561cede83bd8b3d9d0ba17f25cb668de26c3e1a0247bd676416a6e19
verdict: ACCEPT
evaluator: voc-eval2/1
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

3h-M3, before M3's first real run (decided 2026-12-10, 7.533.00's Named, not fixed): while M3's freeze row stands and its mark names default, the deployment's erasure by email reaches default's saved review link rows (step 5's review-links route saves each deployment link it routes, whole, for M4's rollback). So no erasure passes them by, whatever the hold does, and a rollback never writes an erased address back from them.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_row_changed_meanwhile_is_written_again_on_its_new_read
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

after a refused write the row is not read again, so the retry is conditioned on the first read

```diff
diff --git a/voc-datalake/lambda/jobs/retention/saved_links.py b/voc-datalake/lambda/jobs/retention/saved_links.py
--- a/voc-datalake/lambda/jobs/retention/saved_links.py
+++ b/voc-datalake/lambda/jobs/retention/saved_links.py
@@ -137,7 +137,7 @@
                 self._record(f'{record}#done', 'deidentified')
                 workspaces.count(self._run, COUNTER)
                 return
-            current = self._saved(key)
+            current = row  # voc-eval break
         link = (current or {}).get(SAVED_LINK_ATTRIBUTE)
         if isinstance(link, Mapping) and self._people.changes('link', link):
             raise RowKeptChanging('A saved review link kept changing while an address was being erased from it')
```

## Red

```
________ test_a_row_changed_meanwhile_is_written_again_on_its_new_read _________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py:293: in test_a_row_changed_meanwhile_is_written_again_on_its_new_read
    assert second[':old'] == changed['link']   # conditioned on the new read
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert {'audience': ...xample.org']}} == {'audience': ...xample.org']}}
E     
E     Differing items:
E     {'audience': {'mode': 'list', 'emails': ['jane@example.com'], 'domains': ['example.org']}} != {'audience': {'mode': 'list', 'emails': ['jane@example.com', 'kim@example.com'], 'domains': ['example.org']}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_row_changed_meanwhile_is_written_again_on_its_new_read
============================== 1 failed in 0.14s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_row_changed_meanwhile_is_written_again_on_its_new_read
============================== 1 passed in 0.11s ===============================
```

```
============================== 1 passed in 0.11s ===============================
```

```
============================== 1 passed in 0.11s ===============================
```

## Reasons

- **Tests the item.** A row changed meanwhile is written again on its new read.
- **Real path.** The real retention job (lambda/jobs/retention/saved_links.py and handler.py) against moto's tables, as the erasure by email runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (after a refused write the row is not read again, so the retry is conditioned on the first read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.539.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 44 (at 3fe4e1720) as 7.539.00, taken for voc-eval/248 (voc-lead's 17:35 split: 7.539.00's moved test_saved_links.py entries): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
