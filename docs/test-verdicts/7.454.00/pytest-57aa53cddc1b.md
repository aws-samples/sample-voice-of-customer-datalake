---
item: 7.454.00
test: voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspace_person_holding_a_token_is_still_refused
digest: 046f77828f34d40abce01a936cd1abd4110e7eef8a044fe4fe9ee4dec20dc8ad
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

The asks get their workspace form: an ask, its recipients and their mirrors and its listing are a workspace's own (the daily send counts stay the deployment's: one sending account, one quota), every…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspace_person_holding_a_token_is_still_refused
```

## Break

In `voc-datalake/lambda/shared/participants_erasure.py`, `if person.get('token_hashes'):` became `if False:  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_erasure.py b/voc-datalake/lambda/shared/participants_erasure.py
index daf5201d3..2d15df2ca 100644
--- a/voc-datalake/lambda/shared/participants_erasure.py
+++ b/voc-datalake/lambda/shared/participants_erasure.py
@@ -204,7 +204,7 @@ def _erase_workspace(table: Any, person_id: str, legal_basis: str, actor: Mappin
     asks = _ids(rows_read, _ASK_MIRROR_PREFIX, 'ask_id')
     # Read first in a workspace: a person holding a token is refused before anything is written (the tokens are not
     # per workspace yet: none is minted there, so none can be held; 7.454.00 moved the asks).
-    if person.get('token_hashes'):
+    if False:  # voc-eval3 break
         raise NotPerWorkspaceError(f'{PARTICIPANT_ASKS_STORE} is not per workspace yet')
     _record(table, person_id, legal_basis, actor, workspace)
     for list_id in lists:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___________ test_a_workspace_person_holding_a_token_is_still_refused ___________
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py:214: in test_a_workspace_person_holding_a_token_is_still_refused
    with pytest.raises(NotPerWorkspaceError, match='Participant tokens'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE NotPerWorkspaceError

FAILED voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspace_person_holding_a_token_is_still_refused
========================= 1 failed, 10 passed in 1.16s =========================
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

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.47s ===============================
```

## Reasons

`test_a_workspace_person_holding_a_token_is_still_refused`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
