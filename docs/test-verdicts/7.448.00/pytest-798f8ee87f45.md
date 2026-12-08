---
item: 7.448.00
test: voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_probe_in_a_workspace_learns_nothing_of_a_known_external_address
digest: 746bc78c154a574379a1f8210958095ad25de2932eb68f629a05b78a04342656
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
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
index 51b0381fb..ab8f4623b 100644
--- a/voc-datalake/lambda/shared/participants_intake.py
+++ b/voc-datalake/lambda/shared/participants_intake.py
@@ -99,7 +99,7 @@ def collect_people(table: Any, settings: Mapping[str, Any], body: Mapping[str, A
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

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_a_probe_in_a_workspace_learns_nothing_of_a_known_external_address ____
voc-datalake/lambda/shared/test/test_participant_settings_workspace.py:112: in test_a_probe_in_a_workspace_learns_nothing_of_a_known_external_address
    assert (intake.person_ids, [entry['reason'] for entry in intake.rejected]) == ([], [REASON_EXTERNAL])
E   AssertionError: assert (['per_43c9776965a9b49b'], []) == ([], ['external_not_allowed'])
E     
E     At index 0 diff: ['per_43c9776965a9b49b'] != []
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_probe_in_a_workspace_learns_nothing_of_a_known_external_address
============================== 1 failed in 0.47s ===============================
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

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.43s ===============================
```

## Reasons

The email probes (``reader`` False) are refused before the address is looked up when the workspace's settings would refuse it, so the answer never tells whether it is known: an external person the workspace already holds is rejected like a new one, never returned (the deployment's open settings passed in do not decide). Real path: the participants' stores and intake (shared/participants_store.py, participants_intake.py, participants_settings.py), the settings route through the API's handler and M2's own script, over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
