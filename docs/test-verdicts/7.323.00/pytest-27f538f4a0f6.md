---
item: 7.323.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_whose_record_cannot_be_written_deletes_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_whose_record_cannot_be_written_deletes_nothing
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace's record that cannot be written no longer stops the delete. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2019,1 +2019,1 @@
-            raise ServiceError('The reference is archived, but its copies could not be removed; try again') from e
+            pass
```

## Red

```
___ test_a_workspaces_archive_whose_record_cannot_be_written_deletes_nothing ___
<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py:274: in test_a_workspaces_archive_whose_record_cannot_be_written_deletes_nothing
    assert status == 500
E   assert 200 == 500
FAILED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_whose_record_cannot_be_written_deletes_nothing
============================== 1 failed in 0.92s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_whose_record_cannot_be_written_deletes_nothing
============================== 1 passed in 2.11s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

## Reasons

- **tests_item**: with A's audit put refused once, A's archive answers 500 with every copy kept and the row archived, and the retry records and deletes.
- **real_path**: the settings Lambda's own `DELETE /settings/design-system/references/{id}` through its Powertools app (the company-context world of test_company_context_workspace.py: workspaces A and B, the settings and workspaces tables and the raw bucket in moto), with the handler's own scope, gate, archive, S3 delete (`design_logo.delete_previews`, `design_icons.stored_icon_keys`) and audit put (refused once by a wrapper of the real `put_new_audit_row`). The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, statuses and audit fields are the test's literals or objects and rows read back from moto, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
