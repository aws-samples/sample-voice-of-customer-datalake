---
item: 7.471.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_the_deployment_s_reviews_never_count_for_default_s_agent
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_the_deployment_s_reviews_never_count_for_default_s_agent
```

## Break

In `voc-datalake/lambda/agents/heartbeat/handler.py`, `partition = f'DATE#{day}' if workspace is None else date_pk(workspace, day); page = query_partition(workspace, feedback_table, 'gsi1pk', partition,` became `partition = f'DATE#{day}'  # voc-eval3 break: the deployment's reviews, read past the layer too; page = query_partition(None, feedback_table, 'gsi1pk', partition,`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/heartbeat/handler.py b/voc-datalake/lambda/agents/heartbeat/handler.py
index 1cde3e818..857df580b 100644
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -202,12 +202,12 @@ def walk_reviews(feedback_table: Any, scope: Mapping[str, Any], since: datetime,
     fields = ['category', 'subcategory', 'tags', *(['source_platform'] if scope.get('sources') else []),
               *(['feedback_id', '#dims'] if feedback_type else [])]
     for day in store.iter_days(since.strftime('%Y-%m-%d'), now.strftime('%Y-%m-%d')):
-        partition = f'DATE#{day}' if workspace is None else date_pk(workspace, day)
+        partition = f'DATE#{day}'  # voc-eval3 break: the deployment's reviews, read past the layer too
         kwargs: dict[str, Any] = {'IndexName': FEEDBACK_BY_DATE_INDEX, 'ProjectionExpression': ', '.join(fields)}
         if feedback_type:
             kwargs['ExpressionAttributeNames'] = {'#dims': 'dimensions'}
         while True:
-            page = query_partition(workspace, feedback_table, 'gsi1pk', partition,
+            page = query_partition(None, feedback_table, 'gsi1pk', partition,
                                    sort=SortRange('gsi1sk', 'gt', cursor_key), **kwargs)
             for item in page.get('Items', []):
                 if _counted(scope, item, feedback_type):
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestATickWithTheEngineeringScopeSet.test_the_deployment_s_reviews_never_count_for_default_s_agent _
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:87: in test_the_deployment_s_reviews_never_count_for_default_s_agent
    assert hb.run_heartbeat(_context(), now=NOW)['started'] == 0
E   assert 1 == 0

FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_the_deployment_s_reviews_never_count_for_default_s_agent
========================= 2 failed, 9 passed in 1.00s ==========================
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

============================== 1 passed in 0.43s ===============================
```

## Reasons

`test_the_deployment_s_reviews_never_count_for_default_s_agent`: as its name says. Real path: the agents' heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read a stand-in where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
