---
item: 7.323.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_whose_tokens_cannot_be_read_is_an_error_to_retry
digest: db6c17a17fb0ccbf72c4556bdbafa35462121bbda064311847c565ce575fd9e5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: c92ac348a
tree: f9877e613d9b0839a347874122bdcdf655a64535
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

A reference whose tokens cannot be read records no error (the refresh still answers error). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/design_references.py
+++ b/voc-datalake/lambda/shared/design_references.py
@@ -687,1 +687,1 @@
-        record_outcome(table, str(ref_id), error_outcome(str(exc), now), now, workspace=workspace)
+        pass
```

## Red

```
__ test_a_workspaces_refresh_whose_tokens_cannot_be_read_is_an_error_to_retry __
<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py:456: in test_a_workspaces_refresh_whose_tokens_cannot_be_read_is_an_error_to_retry
    assert (row['status'], row['error']) == ('error', 'The design-tool tokens could not be read; try Fetch again')
                           ^^^^^^^^^^^^
E   KeyError: 'error'
FAILED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_whose_tokens_cannot_be_read_is_an_error_to_retry
============================== 1 failed in 1.34s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_whose_tokens_cannot_be_read_is_an_error_to_retry
============================== 1 passed in 1.22s ===============================
```

```
============================== 1 passed in 1.36s ===============================
```

```
============================== 1 passed in 1.24s ===============================
```

## Reasons

- **tests_item**: with SSM throttling A's tokens, the refresh event answers error, fetches nothing, records the try-again message on A's row, and the view still reads A's tokens as none.
- **real_path**: the settings worker's own `design_references.process_reference_event` with the handler's own `_reference_deps` and `_design_tokens` (the company-context world in moto; SSM's `get_parameter` replaced by a throttle, `process_reference` by a recorder of its calls).
- **fails_on_break**: with the break above, the test is red at its own check (Red: the row has no `error`, a KeyError at the test's own read of it). A lenient read (`_design_tokens(workspace, strict=False)` in `_reference_deps`) is red too, but before an assertion: the test's recorder stands in for `process_reference` and returns None, which the worker then reads (a TypeError). So the registered break is the error's record, which the test reads back.
- **not_tautology**: the expected keys, statuses and audit fields are the test's literals or objects and rows read back from moto, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
