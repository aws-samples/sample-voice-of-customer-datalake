---
item: 7.471.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheReadsInAScope::test_daily_counts_read_the_workspace_s_counter_only
digest: e698492ff8d3688506d10c9b2ef397a749f2629d36d24f56872cfa3f3c348e8f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: e1b8b385074cb7dcba9d781425eedd348c981d4d
tree: 1ea02c5eaddf8745e4307efd1daf02a7ab97a2d1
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

The test file run on this break; its section, red at its own assertion:

```
___ TestTheReadsInAScope.test_daily_counts_read_the_workspace_s_counter_only ___
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:133: in test_daily_counts_read_the_workspace_s_counter_only
    assert hb.daily_counts(env.aggregates, pk, '2026-10-01', '2026-10-05', SCOPE) == {'2026-10-04': 3}
E   AssertionError: assert {'2026-10-04': 9} == {'2026-10-04': 3}
E     
E     Differing items:
E     {'2026-10-04': 9} != {'2026-10-04': 3}
E     Use -v to get more diff

FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheReadsInAScope::test_daily_counts_read_the_workspace_s_counter_only
========================= 1 failed, 10 passed in 1.00s =========================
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

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.40s ===============================
```

## Reasons

`test_daily_counts_read_the_workspace_s_counter_only`: as its name says. Real path: the agents' heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read a stand-in where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
