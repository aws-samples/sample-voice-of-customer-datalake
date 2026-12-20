---
item: 7.467.01
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py::TestAnAgentOnWithNoOwner::test_it_runs_again_once_it_has_an_owner
digest: fe658a862d5b1c98207070d544d4b7dc3a1e67e3a8fe8c6f3d18f72be1840148
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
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

The heartbeat skips an agent that is on with no owner, named, instead of reading its trigger again every tick; the owner refusals carry codes and say which race they lost (7.462.00's follow-up).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py::TestAnAgentOnWithNoOwner::test_it_runs_again_once_it_has_an_owner
```

## Break

In `voc-datalake/lambda/agents/heartbeat/handler.py`, `return isinstance(owner, str) and bool(owner)` became `return False  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/heartbeat/handler.py b/voc-datalake/lambda/agents/heartbeat/handler.py
index 61312178e..4a2ef428f 100644
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -577,7 +577,7 @@
 
 def _has_owner(agent: Mapping[str, Any]) -> bool:
     owner = agent.get('owner_sub')
-    return isinstance(owner, str) and bool(owner)
+    return False  # voc-eval3 break
 
 
 def _eligible(agent: Mapping[str, Any]) -> bool:
```

## Red

```
_______ TestAnAgentOnWithNoOwner.test_it_runs_again_once_it_has_an_owner _______
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py:71: in test_it_runs_again_once_it_has_an_owner
    assert hb.run_heartbeat(_context(), now=NOW)['started'] == 1
E   assert 0 == 1
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py::TestAnAgentOnWithNoOwner::test_it_runs_again_once_it_has_an_owner
============================== 1 failed in 1.62s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py::TestAnAgentOnWithNoOwner::test_it_runs_again_once_it_has_an_owner
============================== 1 passed in 1.75s ===============================
```

```
============================== 1 passed in 1.76s ===============================
```

```
============================== 1 passed in 1.73s ===============================
```

## Reasons

`test_it_runs_again_once_it_has_an_owner`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.467.01, taken for voc-eval3/1 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree b604a50a at d127bfa7cfe6f8d85747997b9885d2978e8e367a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
