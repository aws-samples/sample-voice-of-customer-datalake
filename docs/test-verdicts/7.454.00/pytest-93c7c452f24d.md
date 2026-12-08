---
item: 7.454.00
test: voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_person_in_a_workspace_sees_its_own_asks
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_person_in_a_workspace_sees_its_own_asks
```

## Break

In `voc-datalake/lambda/shared/participants_asks.py`, `return {'ask_id': meta['ask_id'], 'subject': meta.get('subject', ''), 'status': rcpt.get('status'),` became `return {'ask_id': meta['ask_id'], 'subject': '', 'status': rcpt.get('status'),`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_asks.py b/voc-datalake/lambda/shared/participants_asks.py
index 7fd22e39e..47a78aa41 100644
--- a/voc-datalake/lambda/shared/participants_asks.py
+++ b/voc-datalake/lambda/shared/participants_asks.py
@@ -218,7 +218,7 @@ def _rows(table: Any, keys: list[dict[str, str]], workspace: WorkspaceScope | No
 
 
 def _person_ask(meta: Mapping[str, Any], rcpt: Mapping[str, Any]) -> dict[str, Any]:
-    return {'ask_id': meta['ask_id'], 'subject': meta.get('subject', ''), 'status': rcpt.get('status'),
+    return {'ask_id': meta['ask_id'], 'subject': '', 'status': rcpt.get('status'),
             'sent_at': rcpt.get('sent_at'), 'responded_at': rcpt.get('responded_at')}
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________________ test_a_person_in_a_workspace_sees_its_own_asks ________________
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py:118: in test_a_person_in_a_workspace_sees_its_own_asks
    assert (asked['ask_id'], asked['status'], asked['subject']) == (ASK_ID, RCPT_QUEUED, 'How did it go?')
E   AssertionError: assert ('ask_0123456... 'queued', '') == ('ask_0123456...w did it go?')
E     
E     At index 2 diff: '' != 'How did it go?'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_person_in_a_workspace_sees_its_own_asks
========================= 1 failed, 10 passed in 1.15s =========================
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

============================== 1 passed in 0.45s ===============================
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

============================== 1 passed in 0.46s ===============================
```

## Reasons

`test_a_person_in_a_workspace_sees_its_own_asks`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
