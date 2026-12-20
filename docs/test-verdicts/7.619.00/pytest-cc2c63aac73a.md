---
item: 7.619.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_engineering.py::TestLockHeal::test_a_disabled_agents_heal_that_fails_is_logged_and_the_others_still_wake
digest: 079316414789e4511fee603e30aa2014936b5276a3e121d22251bd350e86b25c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: d127bfa7cfe6f8d85747997b9885d2978e8e367a
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_engineering.py::TestLockHeal::test_a_disabled_agents_heal_that_fails_is_logged_and_the_others_still_wake
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (d127bfa7c with voc-mp-d's two 7.619.00 hand-overs and voc-mp-g's exact-grants hand-over and engineering cases applied, unstaged) at d127bfa7cfe6f8d85747997b9885d2978e8e367a (tree b604a50a), the gate's own pinned command. The author's tree was not edited.

## Break

A disabled agent's lock heal that fails is no longer caught: the tick fails and the others never wake. In the scratch tree:

```diff
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -596,4 +596,1 @@
-    try:
-        _heal_lock(table, agent, now, workspace)
-    except (ApiError, ClientError, BotoCoreError):
-        logger.exception('Engineering agent run lock not healed', extra={'agent_id': agent.get('agent_id')})
+    _heal_lock(table, agent, now, workspace)
```

## Red

```
_ TestLockHeal.test_a_disabled_agents_heal_that_fails_is_logged_and_the_others_still_wake _
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_engineering.py:393: in test_a_disabled_agents_heal_that_fails_is_logged_and_the_others_still_wake
    assert hb.run_heartbeat(_context(), now=NOW)['outcomes'] == {'started': 1}
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/agents/heartbeat/handler.py:637: in run_heartbeat
    _tick_scope(table, context, now, workspace, outcomes, moved=default is not None)
<scratch>/voc-datalake/lambda/agents/heartbeat/handler.py:755: in _tick_scope
    _heal_disabled(table, agent, now, workspace)
<scratch>/voc-datalake/lambda/agents/heartbeat/handler.py:596: in _heal_disabled
    _heal_lock(table, agent, now, workspace)
<scratch>/voc-datalake/lambda/agents/heartbeat/handler.py:440: in _heal_lock
    return engineering.heal(table, agent, run, now)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<python>/lib/python3.15/unittest/mock.py:1176: in __call__
    return self._mock_call(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<python>/lib/python3.15/unittest/mock.py:1180: in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<python>/lib/python3.15/unittest/mock.py:1241: in _execute_mock_call
    raise effect
E   botocore.exceptions.ClientError: An error occurred (InternalServerError) when calling the GetItem operation: Unknown
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_engineering.py::TestLockHeal::test_a_disabled_agents_heal_that_fails_is_logged_and_the_others_still_wake
============================== 1 failed in 1.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_engineering.py::TestLockHeal::test_a_disabled_agents_heal_that_fails_is_logged_and_the_others_still_wake
============================== 1 passed in 1.80s ===============================
```

```
============================== 1 passed in 1.82s ===============================
```

```
============================== 1 passed in 2.05s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.619.00 (exact grants decided per role, their aspect's priority pinned, and the heartbeat's engineering paths)'s rules, the one the break above breaks (a disabled agent's lock heal that fails is no longer caught: the tick fails and the others never wake).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
