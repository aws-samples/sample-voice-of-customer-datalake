---
item: 7.450.00
test: voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestAWorkspacesOwnErasure::test_it_reaches_that_workspace_s_rows_only
digest: a4b937196d87c1ae873c604070ce1f34ec9f861adc882c9c9c250261b12a4d59
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

VBF-2 part a: an erasure by email now takes the person off Radar's rows that record who saved or started them, in the deployment's scope and every workspace's, default's copies included.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestAWorkspacesOwnErasure::test_it_reaches_that_workspace_s_rows_only
```

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) In `voc-datalake/lambda/jobs/retention/board_ballots.py`, `person_fields.clear_scope(self._run, self._tables, scope, self._people, self._usernames, self._started)` became `if scope is None:  # voc-eval3 break: workspaces not reached; person_fields.clear_scope(self._run, self._tables, scope, self._people, self._usernames, self._started)`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD with voc-mp-j's landing fix staged, tree 605ae714); restored and checked byte for byte.

```diff
--- a/voc-datalake/lambda/jobs/retention/board_ballots.py
+++ b/voc-datalake/lambda/jobs/retention/board_ballots.py
@@ -316,1 +316,2 @@
-        person_fields.clear_scope(self._run, self._tables, scope, self._people, self._usernames, self._started)
+        if scope is None:  # voc-eval2 break
+            person_fields.clear_scope(self._run, self._tables, scope, self._people, self._usernames, self._started)  # voc-eval2 break
```

## Red

```
_____ TestAWorkspacesOwnErasure.test_it_reaches_that_workspace_s_rows_only _____
<scratch>/voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py:159: in test_it_reaches_that_workspace_s_rows_only
    assert named(aws, WS) == NOBODY
E   AssertionError: assert {'config': 'a...af8bfffcf992'} == {'config': No... 'LAST': None}
E     
E     Differing items:
E     {'config': 'avery'} != {'config': None}
E     {'brands': 'avery'} != {'brands': None}
E     {'LAST': '87aa0720-a8d0-45f0-92e9-af8bfffcf992'} != {'LAST': None}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestAWorkspacesOwnErasure::test_it_reaches_that_workspace_s_rows_only
============================== 1 failed in 0.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestAWorkspacesOwnErasure::test_it_reaches_that_workspace_s_rows_only
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

## Reasons

`test_it_reaches_that_workspace_s_rows_only`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Judged at the train, beside the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Refitted** by voc-eval2/1 at 4876bdbff: the Break above is the earlier one's rule on train 65's code (The clear_scope line in BoardBallotEraser is unchanged; only its next line changed (scope_start now takes self._run), so the old context no longer matched); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
