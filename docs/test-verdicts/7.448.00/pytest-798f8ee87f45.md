---
item: 7.448.00
test: voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_probe_in_a_workspace_learns_nothing_of_a_known_external_address
digest: 8b8d80988b090395dfdc306b5062691e185915bafd7535982942fb0061951798
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The participants' engagement settings and the boards' audience get their workspace form, the store judges a new person in a workspace by that workspace's settings, and M2 copies the deployment's enga…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_probe_in_a_workspace_learns_nothing_of_a_known_external_address
```

## Break

In `voc-datalake/lambda/shared/participants_intake.py`, `_checked_before_lookup(judged, entry)` became `_checked_before_lookup(settings, entry)  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_intake.py b/voc-datalake/lambda/shared/participants_intake.py
--- a/voc-datalake/lambda/shared/participants_intake.py
+++ b/voc-datalake/lambda/shared/participants_intake.py
@@ -101,7 +101,7 @@
     for entry in new_people:
         try:
             if not reader:
-                _checked_before_lookup(judged, entry)
+                _checked_before_lookup(settings, entry)  # voc-eval3 break
             person_id, created = upsert_person(table, judged, entry, origin=origin, created_by=created_by,
                                                workspace=workspace)
         except ValueError as exc:
```

## Red

```
____ test_a_probe_in_a_workspace_learns_nothing_of_a_known_external_address ____
<scratch>/voc-datalake/lambda/shared/test/test_participant_settings_workspace.py:112: in test_a_probe_in_a_workspace_learns_nothing_of_a_known_external_address
    assert (intake.person_ids, [entry['reason'] for entry in intake.rejected]) == ([], [REASON_EXTERNAL])
E   AssertionError: assert (['per_038a915957f7dfd6'], []) == ([], ['external_not_allowed'])
E     
E     At index 0 diff: ['per_038a915957f7dfd6'] != []
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_probe_in_a_workspace_learns_nothing_of_a_known_external_address
============================== 1 failed in 0.58s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_probe_in_a_workspace_learns_nothing_of_a_known_external_address
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.90s ===============================
```

## Reasons

The email probes (``reader`` False) are refused before the address is looked up when the workspace's settings would refuse it, so the answer never tells whether it is known: an external person the workspace already holds is rejected like a new one, never returned (the deployment's open settings passed in do not decide). Real path: the participants' stores and intake (shared/participants_store.py, participants_intake.py, participants_settings.py), the settings route through the API's handler and M2's own script, over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.448.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
