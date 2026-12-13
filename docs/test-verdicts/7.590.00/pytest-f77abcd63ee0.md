---
item: 7.590.00
test: voc-datalake/lambda/api/test/test_engineering_agents_scope.py::TestWhereTheyAre::test_one_is_listed_to_defaults_admin_there
digest: 36d45b3a846699d473afc580f8fda833def67250ea0898cc455ec994a3d8127e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 2f3f88774a5a5b7d445ebcc94decbb8d3e8bf17c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_engineering_agents_scope.py::TestWhereTheyAre::test_one_is_listed_to_defaults_admin_there
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

An engineering agent is listed by the directory's admins group, not by default's admin role, so default's admins do not see their agents.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -377,7 +377,7 @@
     """An engineering agent is an administrator's alone (acting for themselves), and only where the module is on;
     and only in the engineering agents' scope (``_engineering_here``: the deployment's, default's once 3g3-c's step 7
     makes them its own)."""
-    return not store.is_engineering_agent(agent) or (_engineering_here(context) and _admin(caller, context)
+    return not store.is_engineering_agent(agent) or (_engineering_here(context) and acts_as_admin(caller)  # voc-eval break
                                                     and engineering_agents_on())
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py F          [100%]
voc-datalake/lambda/api/test/test_engineering_agents_scope.py:75: in test_one_is_listed_to_defaults_admin_there
E   AssertionError: assert False
E    +  where False = <function _lists_engineering at 0xfdb48a7077f0>({'agent_id': 'ag_0123456789ab', 'engineering': {'feedback_type': 'bug'}, 'owner_sub': 'sub-ada', 'owner_username': 'ada'}, Caller(subject='sub-bea', is_admin=False, username='', email='', delegated=False, agent_id='', agent_owner_sub='', agent_editor_subs=()), WorkspaceContext(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', role='admin', na
E    +    where <function _lists_engineering at 0xfdb48a7077f0> = agents_handler._lists_engineering
E    +    and   Caller(subject='sub-bea', is_admin=False, username='', email='', delegated=False, agent_id='', agent_owner_sub='', agent_editor_subs=()) = Caller(subject='sub-bea')
E    +    and   WorkspaceContext(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', role='admin', name='Default', slug='default', platform_admin=False, sub='', member_role='admin') = _context('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
FAILED voc-datalake/lambda/api/test/test_engineering_agents_scope.py::TestWhereTheyAre::test_one_is_listed_to_defaults_admin_there
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `agents_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py .          [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py .          [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py .          [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** One is listed to defaults admin there.
- **Real path.** The real engineering gate, routes, Agents API, heartbeat, MCP handler and run store (lambda/shared/engineering_gate.py, api/agents_handler.py, agents/heartbeat, api/mcp_global_handler.py) run over moto's tables with the projects seam's own resolver; only the clock, the directory and the code host are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (an engineering agent is listed by the directory's admins group, not by default's admin role, so default's admins do not see their agents), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090, tree 2f3f8877), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3, 9bf2da5b5 and 4af849ce8 (as 7.602.00, then 7.590.00), on this same break.
