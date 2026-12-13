---
item: 7.590.00
test: voc-datalake/lambda/api/test/test_engineering_agents_scope.py::test_a_start_in_default_writes_every_row_on_defaults_keys[started]
digest: 36d45b3a846699d473afc580f8fda833def67250ea0898cc455ec994a3d8127e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 3: the engineering agents in default after the move (docs/multi-workspace.md, 3g3-c; the route split's "until 3g3-c"). Nothing changes while the engineering scope is the literal `default` but three things that were wrong already: an engineering call from the web app or MCP inside a workspace no longer sends that workspace's header (with the projects seam on it answered 409 `not_per_workspace_yet`), M2's `agents` step copies the engineering agents and flows instead of refusing them, and a token minted in a workspace is no longer offered the engineering tools. Once M3's step 7 deploy makes the scope default's id (`-c engineeringWorkspace`), the engineering agents act in default, for default's admins.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_engineering_agents_scope.py::test_a_start_in_default_writes_every_row_on_defaults_keys[started]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

A started run's running mark is written on the deployment's keys, so default's run row stays queued.

```diff
diff --git a/voc-datalake/lambda/shared/engineering_agent_runs.py b/voc-datalake/lambda/shared/engineering_agent_runs.py
--- a/voc-datalake/lambda/shared/engineering_agent_runs.py
+++ b/voc-datalake/lambda/shared/engineering_agent_runs.py
@@ -567,7 +567,7 @@
         store.claim_issue_if_free(table, claim)   # (a rerun keeps an earlier claim; a first run takes it)
     answer = invoke_start(client, function, payload)
     if answer.outcome in ('started', 'uncertain'):
-        store.mark_engineering_running(table, agent['agent_id'], run_id, workspace=runs_workspace())
+        store.mark_engineering_running(table, agent['agent_id'], run_id, workspace=None)  # voc-eval break
         store.append_event(table, agent['agent_id'], run_id, 'decision',
                            f'Engineering run {engineering_run_id} started ({start.trigger})', now=now, role='system',
                            workspace=runs_workspace())
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py F          [100%]
voc-datalake/lambda/api/test/test_engineering_agents_scope.py:196: in test_a_start_in_default_writes_every_row_on_defaults_keys
E   AssertionError: assert None == WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E    +  where WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
FAILED voc-datalake/lambda/api/test/test_engineering_agents_scope.py::test_a_start_in_default_writes_every_row_on_defaults_keys[started]
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `engineering_agent_runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py .          [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py .          [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py .          [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A start in default writes every row on defaults keys.
- **Real path.** The real engineering gate, routes, Agents API, heartbeat, MCP handler and run store (lambda/shared/engineering_gate.py, api/agents_handler.py, agents/heartbeat, api/mcp_global_handler.py) run over moto's tables with the projects seam's own resolver; only the clock, the directory and the code host are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a started run's running mark is written on the deployment's keys, so default's run row stays queued), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3, 9bf2da5b5 and 4af849ce8 (as 7.602.00, then 7.590.00), on this same break.
