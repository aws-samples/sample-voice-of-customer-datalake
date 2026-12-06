---
item: 7.392.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_3s_s12a_agent_piece_sends_nothing_by_construction
digest: 73003dfe58d1ad8635631b7317f5d170a496814ef80aac65d3bf3c9bb1cd17b9
verdict: ACCEPT
evaluator: voc-eval/244
author: voc-mp-e/author
sha: de1b9b9d9
tree: ac79cf733585e7e2699cc942537962c962e6faa9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

S12a-2's agent part, plumbing for the runs that 3g3-r moves into workspaces: principal's call into the domain routes names the run's workspace as its X-Workspace-Id whenever its claims carry one, so…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_3s_s12a_agent_piece_sends_nothing_by_construction
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 15's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at de1b9b9d9.

## Break

The agent piece's probe leaves the projects function named for its call, so a real call could invoke it.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -408,7 +408,7 @@
         return DomainResult(status_code=200, payload={})
 
     real, real_delegate = principal.call_domain, mcp_delegate.call_domain
-    function = os.environ.pop(_AGENT_FUNCTION_ENV, None)
+    function = os.environ.get(_AGENT_FUNCTION_ENV)
     principal.call_domain = mcp_delegate.call_domain = stand_in
     try:
         principal.projects('GET', '/projects', {'sub': 'agent:migration-check', WORKSPACE_CLAIM: _STAND_IN_WORKSPACE})
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:733: in test_precondition_3s_s12a_agent_piece_sends_nothing_by_construction
E   AssertionError: assert ['voc-projects-api'] == [None]
E     
E     At index 0 diff: 'voc-projects-api' != None
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_3s_s12a_agent_piece_sends_nothing_by_construction
========================= 1 failed, 1 warning in 0.74s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Precondition 3s s12a agent piece sends nothing by construction.
- **Real path.** The real agents' call (`agents/principal.py`) and the dry run's check of it, run in process with the delegate's invoke replaced by a stand-in that fails the test if reached; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the agent piece's probe leaves the projects function named for its call, so a real call could invoke it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/244 on voc-lead's train 15 as 7.392.00 (at de1b9b9d9, tree ac79cf73), the first record of this test at its landing number: the Break, Red and Green above are this run's.
