---
item: 7.467.01
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py::TestAnAgentOnWithNoOwner::test_new_reviews_are_not_read_again_every_tick
digest: 122f23208e47d4235aac541c17ce628dd6f4f6b08c7db1c0cad680baa80b5f23
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: e1b8b385074cb7dcba9d781425eedd348c981d4d
tree: 43c817834b63e3e23f62b0427c0bca5eabbff28a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The heartbeat skips an agent that is on with no owner, named, instead of reading its trigger again every tick; the owner refusals carry codes and say which race they lost (7.462.00's follow-up).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py::TestAnAgentOnWithNoOwner::test_new_reviews_are_not_read_again_every_tick
```

## Break

In `voc-datalake/lambda/agents/heartbeat/handler.py`, `if not _has_owner(agent):` became `if False:  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/heartbeat/handler.py b/voc-datalake/lambda/agents/heartbeat/handler.py
index 1cde3e818..f34c0c9be 100644
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -476,7 +476,7 @@ def process_agent(table: Any, agent: Mapping[str, Any], ctx: Context) -> str:
     workspace = ctx.workspace
     if _heal_lock(table, agent, ctx.now, workspace):
         return 'active_run'
-    if not _has_owner(agent):
+    if False:  # voc-eval3 break
         # (7.467.01, VBF-2 part b2's follow-up) no run starts without an owner (agents_store.start_run), so its trigger would stay
         # due and be read again every tick: skipped, named, before any trigger is read.
         return store.record_skip(table, agent, NO_OWNER, workspace=workspace)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ TestAnAgentOnWithNoOwner.test_new_reviews_are_not_read_again_every_tick ____
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py:45: in test_new_reviews_are_not_read_again_every_tick
    assert outcomes == [{hb.NO_OWNER: 1}, {hb.NO_OWNER: 1}]
E   AssertionError: assert [{'lock_or_ca...k_or_cap': 1}] == [{'no_owner':...no_owner': 1}]
E     
E     At index 0 diff: {'lock_or_cap': 1} != {'no_owner': 1}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"get_raw_categories_config:548","message":"Loaded 2 categories from settings","timestamp":"2026-12-08 12:00:00,409+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"start_run:1385","message":"Agent run not started","timestamp":"2026-12-08 12:00:00,422+0000","service":"test-voc","agent_id":"ag_f0574a5375f2","reasons":["ConditionalCheckFailed",null],"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"run_heartbeat:579","message":"Agent heartbeat finished","timestamp":"2026-12-08 12:00:00,423+0000","service":"test-voc","evaluated":1,"started":0,"outcomes":{"lock_or_cap":1},"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"start_run:1385","message":"Agent run not started","timestamp":"2026-12-08 12:00:00,434+0000","service":"test-voc","agent_id":"ag_f0574a5375f2","reasons":["ConditionalCheckFailed",null],"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"run_heartbeat:579","message":"Agent heartbeat finished","timestamp":"2026-12-08 12:00:00,434+0000","service":"test-voc","evaluated":1,"started":0,"outcomes":{"lock_or_cap":1},"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:api.py:548 Loaded 2 categories from settings
INFO     test-voc:agents_store.py:1385 Agent run not started
INFO     test-voc:handler.py:579 Agent heartbeat finished
INFO     test-voc:agents_store.py:1385 Agent run not started
INFO     test-voc:handler.py:579 Agent heartbeat finished
=========================== short test summary info ============================
FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py::TestAnAgentOnWithNoOwner::test_new_reviews_are_not_read_again_every_tick
============================== 1 failed in 0.53s ===============================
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

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py .   [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py .   [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py .   [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

`test_new_reviews_are_not_read_again_every_tick`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files, which also moved the code its Break edits, so the Break is the same rule refitted to today's lines; replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
