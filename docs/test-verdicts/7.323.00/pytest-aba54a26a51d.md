---
item: 7.323.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_with_no_saved_tokens_refreshes_with_none_never_an_error
digest: 65509aa657f9faedec48f0038c0db1b2e190e84c0bc5e86617d2ecfb7be543b3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-lead-3h/b4wland
sha: 1745a8fdfcb99795c833856f5bb036d979acc1d7
tree: 091c182ff00887fee02750d2e6244799a5db9e7d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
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
@@ -1534,7 +1534,10 @@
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

```
___ test_a_workspace_with_no_saved_tokens_refreshes_with_none_never_an_error ___
<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py:510: in test_a_workspace_with_no_saved_tokens_refreshes_with_none_never_an_error
    assert secrets == {}
E   AssertionError: assert DepsUnavailable('The design-tool tokens could not be read; try Fetch again') == {}
FAILED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_with_no_saved_tokens_refreshes_with_none_never_an_error
============================== 1 failed in 2.84s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_with_no_saved_tokens_refreshes_with_none_never_an_error
============================== 1 passed in 2.76s ===============================
```

```
============================== 1 passed in 2.77s ===============================
```

```
============================== 1 passed in 2.76s ===============================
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
- **Judged on its rewrite** by voc-eval2/1 at train 48's 6e6183324 (7.561.00): the test was REJECTed (pytest-aba54a26a51d.reject-1.md) because no break of its rule was red at its own assertion; 7.561.00 rewrote it to the shape fix that record named. The Break above is that record's, and the Red and Green are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 48 (at 6e6183324) as 7.323.00, taken for voc-eval (voc-lead's 11:09: train 48's records): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
