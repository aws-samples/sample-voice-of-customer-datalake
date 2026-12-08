---
item: 7.462.00
test: voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::TestAnAgentAlreadyOff::test_it_is_left_ownerless_and_not_counted
digest: 5d6e9abac4e588091f8756c766421786edbb468075c8c310fbd9a4b45df969de
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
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

An erasure by email turns off every agent that ran as the person and clears its owner; the administrator who turns such an agent on again becomes its owner, and no run of an ownerless agent starts.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::TestAnAgentAlreadyOff::test_it_is_left_ownerless_and_not_counted
```

## Break

In `voc-datalake/lambda/jobs/retention/person_fields.py`, `if row.get('enabled') is True:` became `if True:  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/person_fields.py b/voc-datalake/lambda/jobs/retention/person_fields.py
index fa9e8ca31..9c6c9fc52 100644
--- a/voc-datalake/lambda/jobs/retention/person_fields.py
+++ b/voc-datalake/lambda/jobs/retention/person_fields.py
@@ -250,7 +250,7 @@ def _clear_agent_row(run: dict[str, Any], view: Any, row: Mapping[str, Any], peo
     key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
     cleared = 0
     if owner is not None and _turned_off(view, key, *owner):
-        if row.get('enabled') is True:
+        if True:  # voc-eval3 break
             workspaces.count(run, AGENTS_TURNED_OFF_COUNTER)
         # (the turn-off REMOVEd it with the pause: cleared, so counted, its own update saved)
         cleared += matched.pop(('paused_by',), None) is not None
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______ TestAnAgentAlreadyOff.test_it_is_left_ownerless_and_not_counted ________
voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py:227: in test_it_is_left_ownerless_and_not_counted
    assert TURNED_OFF not in _job(aws)
E   AssertionError: assert 'agents_turned_off' not in {'pk': 'JOB#erasure', 'sk': 'er_00000000c0de', 'job_id': 'er_00000000c0de', 'status': 'completed', ...}
E    +  where {'pk': 'JOB#erasure', 'sk': 'er_00000000c0de', 'job_id': 'er_00000000c0de', 'status': 'completed', ...} = _job({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...})

FAILED voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::TestAnAgentAlreadyOff::test_it_is_left_ownerless_and_not_counted
========================= 1 failed, 14 passed in 3.59s =========================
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

voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py .    [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py .    [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py .    [100%]

============================== 1 passed in 0.50s ===============================
```

## Reasons

`test_it_is_left_ownerless_and_not_counted`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
