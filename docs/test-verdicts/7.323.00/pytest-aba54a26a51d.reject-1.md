---
item: 7.323.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_with_no_saved_tokens_refreshes_with_none_never_an_error
digest: edcdcbc39569ad1eb7848bea55ee3c4d70ee59cd94fec0e4bf268ea27af1650b
verdict: REJECT
evaluator: voc-eval3/1
author: voc-lead-3h/b4wland
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: false
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Company context per workspace, part 2b's two follow-ups, behind the projects' switch (`RESOLVE`).
- A workspace's archive of a design reference writes its `AUDIT#WS#{ws}` row (`design_reference_copies`) before it
  deletes the reference's read copies: a record refused is a 500 with every copy kept, and a retry records and
  deletes; an S3 refusal after the record leaves the attempt recorded. The deployment's archive is unchanged.
- The settings worker reads a workspace's design-tool tokens strictly: one that cannot be read (an SSM fault or
  throttle) records "The design-tool tokens could not be read; try Fetch again" and fetches nothing
  (`design_references.DepsUnavailable`), never a token-less read. The design system's view stays lenient.
- With the switch off, the deployment's, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_with_no_saved_tokens_refreshes_with_none_never_an_error
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the train's committed
tip, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The worker's strict read takes a workspace with no saved tokens for one whose tokens cannot be read. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index d103004dd..58e63d944 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1532,7 +1532,10 @@ def _workspace_tokens(workspace: WorkspaceScope, *, strict: bool) -> dict:
     if not prefix:
         return {}
     try:
-        return read_design_tools(get_ssm_client(), prefix, workspace.ws)
+        tokens = read_design_tools(get_ssm_client(), prefix, workspace.ws)
+        if strict and not tokens:
+            raise design_references.DepsUnavailable(TOKENS_UNREADABLE)
+        return tokens
     except (ClientError, BotoCoreError, MalformedCredentials, ValueError) as e:
         # ValueError: a prefix CDK handed malformed (shared/workspace_ids.py refuses it before any call).
         logger.warning(f"A workspace's design-tool tokens are unreadable: {type(e).__name__}")
```

## Red

The recorded break replayed on this tree. The test is red by a crash, NOT at its own assertion:

```
___ test_a_workspace_with_no_saved_tokens_refreshes_with_none_never_an_error ___
voc-datalake/lambda/api/test/test_design_objects_workspace.py:505: in test_a_workspace_with_no_saved_tokens_refreshes_with_none_never_an_error
    assert settings_handler._reference_deps(WorkspaceScope(WS_A), 'figma').secrets == {}
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/api/settings_handler.py:2169: in _reference_deps
    secrets = _design_tokens(workspace, strict=True) if uses_tokens else {}
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/api/settings_handler.py:1551: in _design_tokens
    return _read_integration_secret() if workspace is None else _workspace_tokens(workspace, strict=strict)
                                                                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/api/settings_handler.py:1538: in _workspace_tokens
    raise design_references.DepsUnavailable(TOKENS_UNREADABLE)
E   shared.design_references.DepsUnavailable: The design-tool tokens could not be read; try Fetch again
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_with_no_saved_tokens_refreshes_with_none_never_an_error
============================== 1 failed in 1.21s ===============================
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

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 1.15s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 1.14s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 1.15s ===============================
```

## Reasons

- **tests_item**: a workspace that saved no tokens (no parameter) gets a worker with no tokens, never the could-not-be-read error.
- **real_path**: the settings worker's own `_reference_deps` (with `_design_tokens` and `_workspace_tokens`) in the company-context world (moto: SSM, the settings and workspaces tables).
- **fails_on_break**: with the break above, the test is red at its own check (Red: `_reference_deps` raises `DepsUnavailable` inside the assertion, for a workspace that has simply saved none).
- **not_tautology**: the expected keys, statuses and audit fields are the test's literals or objects and rows read back from moto, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): 7.341.00 (voc-mp-i's follow-ups 2) changed this test's file (its cases, helpers and two fixed tests), so its digest moved; its assertions are unchanged. 7.341.00 rewrote the code around the recorded break, so the same change was made again on today's code; the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.

## Why REJECT (train 47 (A), voc-eval3/1, at 688a5a0a4)

- **fails_on_break (false): no break of the rule is red at the test's own assertion.** The Red above is the recorded Break's replay, a crash (`shared.design_references.DepsUnavailable: The design-tool tokens could not be read; try Fetch again`), which my re-record of 07:3x wrongly took as red (voc-lead 07:46). The rule is that the worker's strict read never takes a workspace with no saved tokens for one whose tokens cannot be read, and the strict read's only answer for 'cannot be read' is design_references.DepsUnavailable raised out of _reference_deps (no value is returned on that path); the test calls _reference_deps inside its assert expression, so every break of this rule raises there, before the comparison with {} can report (returning some non-empty secrets instead would break a different rule, reading tokens that were never saved).
- **The test-shape fix (for the item's author; the behaviour is unchanged):** Catch the refusal before comparing, e.g. `try: secrets = settings_handler._reference_deps(WorkspaceScope(WS_A), 'figma').secrets` / `except design_references.DepsUnavailable as exc: secrets = exc` and then `assert secrets == {}`, so the break is red at the test's own assert.
