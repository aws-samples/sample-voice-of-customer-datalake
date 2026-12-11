---
item: 7.462.00
test: voc-datalake/lambda/api/test/test_agents_owner_first.py::TestNoRunActsAsNoOne::test_no_start_takes_an_ownerless_agent_whatever_it_read
digest: 33e251739cac93de2b411e98767cabf7f653981a51b8597ca72fd3b619b57b45
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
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

An erasure by email turns off every agent that ran as the person and clears its owner; the administrator who turns such an agent on again becomes its owner, and no run of an ownerless agent starts.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_owner_first.py::TestNoRunActsAsNoOne::test_no_start_takes_an_ownerless_agent_whatever_it_read
```

## Break

In `voc-datalake/lambda/shared/agents_store.py`, `' AND attribute_type(#owner, :text) AND #owner <> :nobody')` became `' AND (attribute_type(#owner, :text) OR attribute_not_exists(#owner) OR #owner = :nobody)')  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/agents_store.py b/voc-datalake/lambda/shared/agents_store.py
index ead471826..a2ccd28ed 100644
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -1323,7 +1323,7 @@ def start_run(table: Any, agent: Mapping[str, Any], request: RunStart, *, now: d
     values.update({':archived': AGENT_STATUS_ARCHIVED, ':zero': 0, ':inc': 1, ':text': 'S', ':nobody': ''})
     update = f'SET {clause}, runs_total = if_not_exists(runs_total, :zero) + :inc'
     condition = ('attribute_exists(pk) AND #status <> :archived AND attribute_not_exists(active_run_id)'
-                 ' AND attribute_type(#owner, :text) AND #owner <> :nobody')
+                 ' AND (attribute_type(#owner, :text) OR attribute_not_exists(#owner) OR #owner = :nobody)')  # voc-eval3 break
     if request.counts_against_daily_cap:
         cap_set, cap_condition, cap_values = _daily_cap_clause(agent, now.strftime('%Y-%m-%d'), request.daily_cap)
         update, condition = f'{update}, {cap_set}', f'{condition} AND {cap_condition}'
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestNoRunActsAsNoOne.test_no_start_takes_an_ownerless_agent_whatever_it_read _
voc-datalake/lambda/api/test/test_agents_owner_first.py:130: in test_no_start_takes_an_ownerless_agent_whatever_it_read
    assert (run, 'active_run_id' in _stored(env, agent_id)) == (None, False)
E   AssertionError: assert ({'pk': 'AGEN...', ...}, True) == (None, False)
E     
E     At index 0 diff: {'pk': 'AGENT#ag_5f4733f38e52', 'sk': 'RUN#ar_01a264f97820daf13722', 'gsi1pk': 'RUNS_ACTIVE', 'gsi1sk': '2026-12-11T12:00:00+00:00#ar_01a264f97820daf13722', 'run_id': 'ar_01a264f97820daf13722', 'agent_id': 'ag_5f4733f38e52', 'status': 'queued', 'trigger': 'manual', 'trigger_detail': {}, 'requested_by': 'heartbeat', 'started_at': '2026-12-11T12:00:00+00:00', 'workflow_id': 'wf_5c59732b5037', 'workflow_revision': 1, 'model_calls': 0, 'event_seq': 0} != None
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_agent:603","message":"Agent created","timestamp":"2026-12-11 12:00:00,537+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260520741414496'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='260520741414832'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260520741415168'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260520741415504'>","agent_id":"ag_5f4733f38e52","workspace_id":"DEPLOYMENT"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,538+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260520741414496'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='260520741415168'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='260520741415504'>","cpu_ms":10.4,"wall_ms":10.4,"cpu_pct_of_allocation":691.0,"workspace_id":"DEPLOYMENT"}
{"_aws":{"Timestamp":1796990400538,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='260520741414496'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:agents_handler.py:603 Agent created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_agents_owner_first.py::TestNoRunActsAsNoOne::test_no_start_takes_an_ownerless_agent_whatever_it_read
============================== 1 failed in 0.70s ===============================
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

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.68s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.68s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.66s ===============================
```

## Reasons

The scheduler, Run now and an engineering start go through store.start_run, which holds its write to an agent that still has an owner: a start that read the agent before the erasure starts nothing. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
