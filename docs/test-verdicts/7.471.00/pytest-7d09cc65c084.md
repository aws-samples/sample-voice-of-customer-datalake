---
item: 7.471.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheReadsInAScope::test_daily_counts_read_the_workspace_s_counter_only
digest: ba42a19cc335a09748347b730c8c5cd496e4a512b31c31604cc2fcd1bc0fde6f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 07e3d7e4e7f261809d503767955457a370dd4239
tree: dac327d677bc536736b42a70f0c6da6edd83d7b7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-r2b: the agents' heartbeat wakes default's agents in default's workspace (on 7.470.00, r2a).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheReadsInAScope::test_daily_counts_read_the_workspace_s_counter_only
```

## Break

In `voc-datalake/lambda/agents/heartbeat/handler.py`, `page = query_partition(workspace, aggregates_table, 'pk', pk,` became `page = query_partition(None, aggregates_table, 'pk', pk.split('#', 2)[2],  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/heartbeat/handler.py b/voc-datalake/lambda/agents/heartbeat/handler.py
index 1cde3e818..6b8559c59 100644
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -242,7 +242,7 @@ def daily_counts(aggregates_table: Any, pk: str, first_day: str, last_day: str,
             FilterExpression=Attr('count').exists(),
         )
     else:
-        page = query_partition(workspace, aggregates_table, 'pk', pk,
+        page = query_partition(None, aggregates_table, 'pk', pk.split('#', 2)[2],  # voc-eval3 break
                                sort=SortRange('sk', 'between', first_day, last_day),
                                FilterExpression='attribute_exists(#count)', ExpressionAttributeNames={'#count': 'count'})
     counts: dict[str, int] = {}
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ TestTheReadsInAScope.test_daily_counts_read_the_workspace_s_counter_only ___
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:149: in test_daily_counts_read_the_workspace_s_counter_only
    assert hb.daily_counts(env.aggregates, pk, '2026-10-01', '2026-10-05', SCOPE) == {'2026-10-04': 3}
E   AssertionError: assert {'2026-10-04': 9} == {'2026-10-04': 3}
E     
E     Differing items:
E     {'2026-10-04': 9} != {'2026-10-04': 3}
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheReadsInAScope::test_daily_counts_read_the_workspace_s_counter_only
============================== 1 failed in 0.45s ===============================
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

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.43s ===============================
```

## Reasons

`test_daily_counts_read_the_workspace_s_counter_only`: as its name says. Real path: the agents' heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read a stand-in where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
