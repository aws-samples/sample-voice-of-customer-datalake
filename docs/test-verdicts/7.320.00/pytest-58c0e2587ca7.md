---
item: 7.320.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_deletes_its_own_copies_only_and_records_it_in_the_workspace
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

Company context per workspace, part 2b, its first slice, behind the projects' switch (`RESOLVE`).
- A workspace admin's archive of one of its own design references also deletes that reference's read copies (its logo
  previews, the sanitised SVG, its copied icons; every version) under the workspace's own
  `ws/{ws}/company-context/design/`, never the deployment's or another workspace's copies under the same id, nor the
  upload; and records it in the workspace's audit (`AUDIT#WS#{ws}`, kind `design_reference_copies`).
- S3 refusing the delete answers 503 with the row archived (safe to repeat). Since 7.323.00 the workspace's record is
  written before the delete, so the attempt is recorded.
- The settings role's one version-delete statement names `logo_preview_*` and `icons_*` under one workspace id, beside
  the deployment's.
- With the switch off, the deployment's archive, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_deletes_its_own_copies_only_and_records_it_in_the_workspace
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace's archive deletes no copies and records nothing (7.313.00's rule put back). In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1998,2 +1998,3 @@
-    _delete_reference_copies(table, ref_id, workspace)
-    return {'reference': _reference_answer(table, ref_id, workspace)}
+    if workspace is None:
+        _delete_reference_copies(table, ref_id, workspace)
+    return {'reference': _reference_answer(table, ref_id, workspace)}
```

## Red

```
_ test_a_workspaces_archive_deletes_its_own_copies_only_and_records_it_in_the_workspace _
<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py:230: in test_a_workspaces_archive_deletes_its_own_copies_only_and_records_it_in_the_workspace
    assert _keys() == sorted(kept)
E   AssertionError: assert ['company-con...0a1.svg', ...] == ['company-con...0a1.png', ...]
E     
E     At index 3 diff: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/company-context/design/icons_ref_0000000000a1/d1.png' != 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/company-context/design/upload_ref_0000000000a1.png'
E     Left contains 3 more items, first extra item: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/icons_ref_0000000000a1/d1.png'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_deletes_its_own_copies_only_and_records_it_in_the_workspace
============================== 1 failed in 0.93s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_deletes_its_own_copies_only_and_records_it_in_the_workspace
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

## Reasons

- **tests_item**: A's archive of its reference leaves exactly the deployment's and B's copies under the same id and A's upload (A's preview, SVG and icon gone), the row archived and the deployment's reference ready, and one `design_reference_copies` row in A's audit naming the reference and Ada (none in B's, no `AUDIT#delete`).
- **real_path**: the settings Lambda's own `DELETE /settings/design-system/references/{id}` through its Powertools app (the company-context world of test_company_context_workspace.py: workspaces A and B, the settings and workspaces tables and the raw bucket in moto), with the handler's own scope, gate, archive, S3 delete (`design_logo.delete_previews`, `design_icons.stored_icon_keys`) and audit put. The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, statuses and audit fields are the test's literals or objects and rows read back from moto, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
