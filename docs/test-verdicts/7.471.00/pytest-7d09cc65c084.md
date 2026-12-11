---
item: 7.471.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheReadsInAScope::test_daily_counts_read_the_workspace_s_counter_only
digest: 3252378a5102e46d65e1954e6a217dbf3c9a89805d16f5228553daeb1192507b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-l/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -242,7 +242,7 @@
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

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py F  [100%]
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:149: in test_daily_counts_read_the_workspace_s_counter_only
E   AssertionError: assert {'2026-10-04': 9} == {'2026-10-04': 3}
E     
E     Differing items:
E     {'2026-10-04': 9} != {'2026-10-04': 3}
E     Use -v to get more diff
FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheReadsInAScope::test_daily_counts_read_the_workspace_s_counter_only
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_daily_counts_read_the_workspace_s_counter_only`: as its name says. Real path: the agents' heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read a stand-in where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.471.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
