---
item: 7.471.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_the_deployment_s_reviews_never_count_for_default_s_agent
digest: 3252378a5102e46d65e1954e6a217dbf3c9a89805d16f5228553daeb1192507b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestATickWithTheEngineeringScopeSet.test_the_deployment_s_reviews_never_count_for_default_s_agent _
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:87: in test_the_deployment_s_reviews_never_count_for_default_s_agent
    assert hb.run_heartbeat(_context(), now=NOW)['started'] == 0
E   assert 1 == 0
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"get_raw_categories_config:595","message":"Loaded 2 categories from settings","timestamp":"2026-12-11 12:00:00,393+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"get_raw_categories_config:595","message":"Loaded 2 categories from settings","timestamp":"2026-12-11 12:00:00,401+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"process_agent:507","message":"Agent run started","timestamp":"2026-12-11 12:00:00,419+0000","service":"test-voc","agent_id":"ag_d805558ad143","run_id":"ar_01a10b660dc0a7e8b258","trigger":"new_reviews","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"run_heartbeat:593","message":"Agent heartbeat finished","timestamp":"2026-12-11 12:00:00,420+0000","service":"test-voc","evaluated":1,"started":1,"outcomes":{"started":1},"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:api.py:595 Loaded 2 categories from settings
INFO     test-voc:api.py:595 Loaded 2 categories from settings
INFO     test-voc:handler.py:507 Agent run started
INFO     test-voc:handler.py:593 Agent heartbeat finished
=========================== short test summary info ============================
FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_the_deployment_s_reviews_never_count_for_default_s_agent
============================== 1 failed in 0.52s ===============================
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

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

`test_the_deployment_s_reviews_never_count_for_default_s_agent`: as its name says. Real path: the agents' heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read a stand-in where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
