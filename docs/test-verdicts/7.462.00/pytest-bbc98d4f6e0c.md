---
item: 7.462.00
test: voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::TestAnAgentAlreadyOff::test_it_is_left_ownerless_and_not_counted
digest: 8275d1f7c7af7cc3b86d452a923044bcf681b9d33df3fa2d408a94d4d3d250c6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/lambda/jobs/retention/person_fields.py`, `if row.get('enabled') is True:` became `if True:  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/person_fields.py b/voc-datalake/lambda/jobs/retention/person_fields.py
index 246f73259..cb0df0650 100644
--- a/voc-datalake/lambda/jobs/retention/person_fields.py
+++ b/voc-datalake/lambda/jobs/retention/person_fields.py
@@ -296,7 +296,7 @@
     key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
     cleared_paths = 0
     if owner is not None and _turned_off(view, key, *owner):
-        if row.get('enabled') is True:
+        if True:  # voc-eval3 break
             workspaces.count(run, AGENTS_TURNED_OFF_COUNTER)
         # (the turn-off REMOVEd it with the pause: cleared, so counted, its own update saved)
         cleared_paths += matched.pop(('paused_by',), None) is not None
```

## Red

```
_______ TestAnAgentAlreadyOff.test_it_is_left_ownerless_and_not_counted ________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py:227: in test_it_is_left_ownerless_and_not_counted
    assert TURNED_OFF not in _job(aws)
E   AssertionError: assert 'agents_turned_off' not in {'pk': 'JOB#erasure', 'sk': 'er_00000000c0de', 'job_id': 'er_00000000c0de', 'status': 'completed', ...}
E    +  where {'pk': 'JOB#erasure', 'sk': 'er_00000000c0de', 'job_id': 'er_00000000c0de', 'status': 'completed', ...} = _job({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...})
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::TestAnAgentAlreadyOff::test_it_is_left_ownerless_and_not_counted
============================== 1 failed in 1.39s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::TestAnAgentAlreadyOff::test_it_is_left_ownerless_and_not_counted
============================== 1 passed in 1.33s ===============================
```

```
============================== 1 passed in 1.34s ===============================
```

```
============================== 1 passed in 1.38s ===============================
```

## Reasons

`test_it_is_left_ownerless_and_not_counted`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
