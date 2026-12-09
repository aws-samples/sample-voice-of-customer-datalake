---
item: 7.171.00
test: voc-datalake/lambda/jobs/retention/test/test_board_ballots.py::TestWhoTheAddressNames::test_a_namesake_s_legacy_label_is_left_and_listed_for_review
digest: b70061d20b427fefbd4da5d8fcd741c55c8ef73f2aa1d53c6d156eb6713d2499
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A fix to 7.147.00's ballots erasure: a scoring setup's editor is kept by sub (`CONFIG.updated_by_sub`, never shown), so an erasure rewrites a setup's editor label only when that sub is the erased person's, never a same-named colleague's; a legacy setup (a name only) is never rewritten and, when its label matches the person's name, is listed for review (`prioritization/config`).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_ballots.py::TestWhoTheAddressNames::test_a_namesake_s_legacy_label_is_left_and_listed_for_review
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/lib` were made equal to the author's staged tree (34034f02), on Python 3.15.2, one test at a time. The author's tree was not edited. Recorded at 11af7ee57 (7.147.00, the author's HEAD): the break's file, jobs/retention/board_ballots.py, is 7.147.00's and is not on origin yet, so it does not exist at 15c51a36e. voc-lead's carry records it again on its own line.

## Break

A legacy setup whose label matches the person's name is listed under a wrong route (`prioritization/config-x`, not its own).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/board_ballots.py b/voc-datalake/lambda/jobs/retention/board_ballots.py
--- a/voc-datalake/lambda/jobs/retention/board_ballots.py
+++ b/voc-datalake/lambda/jobs/retention/board_ballots.py
@@ -301,7 +301,7 @@
             elif _label(item.get('updated_by')) in self._labels:
                 # Saved before its editor's sub was kept: a name only, which cannot be tied to the person. Never
                 # rewritten; listed for an admin to clear if it is them.
-                note_review_file(self._run, scoped_object_key(scope, SETUP_ROUTE))
+                note_review_file(self._run, SETUP_ROUTE + '-x')
 
     # ── Resolve and save ──────────────────────────────────────────────────────────────────────────────────────────
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestWhoTheAddressNames.test_a_namesake_s_legacy_label_is_left_and_listed_for_review _
voc-datalake/lambda/jobs/retention/test/test_board_ballots.py:558: in test_a_namesake_s_legacy_label_is_left_and_listed_for_review
    assert row['files_needing_review']['keys'] == [f'ws/{WS}/prioritization/config']
E   AssertionError: assert ['prioritization/config-x'] == ['ws/ws_01JC3...ation/config']
E     
E     At index 0 diff: 'prioritization/config-x' != 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prioritization/config'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_board_ballots.py::TestWhoTheAddressNames::test_a_namesake_s_legacy_label_is_left_and_listed_for_review
============================== 1 failed in 0.58s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_ballots.py .          [100%]

============================== 1 passed in 0.52s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_ballots.py .          [100%]

============================== 1 passed in 0.54s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_ballots.py .          [100%]

============================== 1 passed in 0.53s ===============================
```

## Reasons

- **Tests the item.** A namesake's legacy setup label must be left as it is and listed on the job's review list by its route.
- **Real path.** `handler.handle_event` runs the real retention worker over moto tables and a recording user pool (the store and directory edges): the phase's walk of the boards' rows, the setup's conditioned update and the job's review list.
- **Not a tautology.** The labels, subs and review routes are literals of the test, and the rows are read back from the tables.
- **Fails on the break.** With the setup listed under a wrong route, the review list names that route, not the setup's (line 556).
- **Stable.** Green 3/3 after the restore (and its file, 43 passed, before the breaks); no sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- (voc-eval/49) Recorded on this break, not on the listing removed: with nothing listed, the job row has no `files_needing_review` and the test reads it before its comparison, a KeyError, which does not count. A nit for the author: reading the review list with a default (e.g. `.get("files_needing_review", {})`) would let the listing removed count too.
- **Judged again** by voc-eval/70 on tree 3e63e0ae (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.171.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.171.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 23 (at 05fd5383d) as 7.171.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.171.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 27's frozen sha (a38210c7d) with voc-mp-j's landing fix staged (tree 605ae714), taken for voc-eval (its session gone; voc-lead's ask): the entry moved with the landing fix's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
