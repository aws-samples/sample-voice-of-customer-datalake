---
item: 7.448.00
test: voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_new_person_in_a_workspace_is_judged_by_its_own_settings_not_the_ones_passed
digest: f32f4599315c1b97e053a4e28b08e1ca5f5ec103fef9eb46cd6e5bd4cb512ed5
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: a38210c7d30065b31094f17136ad139c8763f80a
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_new_person_in_a_workspace_is_judged_by_its_own_settings_not_the_ones_passed
```

## Break

In `voc-datalake/lambda/shared/participants_store.py`, `judged = settings if workspace is None else load_settings(table, workspace=workspace)` became `judged = settings  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_store.py b/voc-datalake/lambda/shared/participants_store.py
index 4238e16dd..e4b92c72d 100644
--- a/voc-datalake/lambda/shared/participants_store.py
+++ b/voc-datalake/lambda/shared/participants_store.py
@@ -167,7 +167,7 @@ def upsert_person(table: Any, settings: Mapping[str, Any], raw: Mapping[str, Any
     existing = find_person_id(table, email_lc, workspace=workspace)
     if existing:
         return existing, False
-    judged = settings if workspace is None else load_settings(table, workspace=workspace)
+    judged = settings  # voc-eval3 break
     if not may_add_person(judged, email_lc):
         raise ValueError(REASON_EXTERNAL)
     try:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_new_person_in_a_workspace_is_judged_by_its_own_settings_not_the_ones_passed _
voc-datalake/lambda/shared/test/test_participant_settings_workspace.py:75: in test_a_new_person_in_a_workspace_is_judged_by_its_own_settings_not_the_ones_passed
    with pytest.raises(ValueError, match=REASON_EXTERNAL):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ValueError

FAILED voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_new_person_in_a_workspace_is_judged_by_its_own_settings_not_the_ones_passed
========================= 3 failed, 11 passed in 1.79s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.51s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.52s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.51s ===============================
```

## Reasons

The workspace's settings refuse an external address even when the caller passes the deployment's open ones; its company's address is added. Real path: the participants' stores and intake (shared/participants_store.py, participants_intake.py, participants_settings.py), the settings route through the API's handler and M2's own script, over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
