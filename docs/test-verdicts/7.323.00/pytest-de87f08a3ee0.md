---
item: 7.323.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_whose_tokens_cannot_be_read_is_an_error_to_retry
digest: edcdcbc39569ad1eb7848bea55ee3c4d70ee59cd94fec0e4bf268ea27af1650b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_whose_tokens_cannot_be_read_is_an_error_to_retry
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

(Refitted to the code as it is now, the same rule: A reference whose tokens cannot be read records no error to retry: its outcome is still written with status 'error' but an empty reason in place of the try-again message, so the test's own (status, error) comparison fails.) A reference whose tokens cannot be read records no error (the refresh still answers error). In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/shared/design_references.py b/voc-datalake/lambda/shared/design_references.py
index e6c94f9b6..e84978b80 100644
--- a/voc-datalake/lambda/shared/design_references.py
+++ b/voc-datalake/lambda/shared/design_references.py
@@ -724,7 +724,7 @@ def process_reference_event(table: Any, event: Mapping[str, Any],
     except DepsUnavailable as exc:
         # Recorded as an error to try again, never read as a collaborator that is not there (no tokens).
         now = now_iso()
-        record_outcome(table, str(ref_id), error_outcome(str(exc), now), now, workspace=workspace)
+        record_outcome(table, str(ref_id), error_outcome('', now), now, workspace=workspace)  # voc-eval3 break
         logger.warning('Design reference refresh not started: a collaborator is unavailable')
         return {'status': 'error'}
     outcome = process_reference(table, item, deps)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_a_workspaces_refresh_whose_tokens_cannot_be_read_is_an_error_to_retry __
voc-datalake/lambda/api/test/test_design_objects_workspace.py:481: in test_a_workspaces_refresh_whose_tokens_cannot_be_read_is_an_error_to_retry
    assert (row['status'], row['error']) == ('error', 'The design-tool tokens could not be read; try Fetch again')
E   AssertionError: assert ('error', '') == ('error', 'Th... Fetch again')
E     
E     At index 1 diff: '' != 'The design-tool tokens could not be read; try Fetch again'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"WARNING","location":"_workspace_tokens:1539","message":"A workspace's design-tool tokens are unreadable: ClientError","timestamp":"2026-12-11 12:00:01,129+0000","service":"test-voc-api","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"WARNING","location":"process_reference_event:728","message":"Design reference refresh not started: a collaborator is unavailable","timestamp":"2026-12-11 12:00:01,133+0000","service":"test-voc-api","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
WARNING  test-voc-api:settings_handler.py:1539 A workspace's design-tool tokens are unreadable: ClientError
WARNING  test-voc-api:design_references.py:728 Design reference refresh not started: a collaborator is unavailable
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_whose_tokens_cannot_be_read_is_an_error_to_retry
============================== 1 failed in 1.29s ===============================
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

============================== 1 passed in 1.28s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 1.20s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 1.16s ===============================
```

## Reasons

- **tests_item**: with SSM throttling A's tokens, the refresh event answers error, fetches nothing, records the try-again message on A's row, and the view still reads A's tokens as none.
- **real_path**: the settings worker's own `design_references.process_reference_event` with the handler's own `_reference_deps` and `_design_tokens` (the company-context world in moto; SSM's `get_parameter` replaced by a throttle, `process_reference` by a recorder of its calls).
- **fails_on_break**: with the break above, the test is red at its own check (Red: the row has no `error`, a KeyError at the test's own read of it). A lenient read (`_design_tokens(workspace, strict=False)` in `_reference_deps`) is red too, but before an assertion: the test's recorder stands in for `process_reference` and returns None, which the worker then reads (a TypeError). So the registered break is the error's record, which the test reads back.
- **not_tautology**: the expected keys, statuses and audit fields are the test's literals or objects and rows read back from moto, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): 7.341.00 (voc-mp-i's follow-ups 2) changed this test's file (its cases, helpers and two fixed tests), so its digest moved; its assertions are unchanged. 7.341.00 rewrote the code around the recorded break, so the same change was made again on today's code; the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
