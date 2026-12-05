---
item: 7.320.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_whose_copies_s3_refuses_is_a_503_to_retry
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_whose_copies_s3_refuses_is_a_503_to_retry
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

S3 refusing the delete is swallowed: the archive answers 200 and records the delete. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2025,3 +2025,2 @@
-        except design_logo.LogoPreviewDeleteError as e:
-            raise ServiceUnavailableError('The reference is archived, but its logo preview could not be '
-                                          'removed; try again') from e
+        except design_logo.LogoPreviewDeleteError:
+            pass
```

## Red

```
_____ test_a_workspaces_archive_whose_copies_s3_refuses_is_a_503_to_retry ______
<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py:251: in test_a_workspaces_archive_whose_copies_s3_refuses_is_a_503_to_retry
    assert status == 503
E   assert 200 == 503
FAILED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_whose_copies_s3_refuses_is_a_503_to_retry
============================== 1 failed in 0.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_archive_whose_copies_s3_refuses_is_a_503_to_retry
============================== 1 passed in 1.31s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 1.35s ===============================
```

## Reasons

- **tests_item**: with S3 refusing the delete, A's archive answers 503, the row is archived, and A's audit holds the one `design_reference_copies` row of the attempt, written before the delete (7.323.00).
- **real_path**: the settings Lambda's own `DELETE /settings/design-system/references/{id}` through its Powertools app (the company-context world of test_company_context_workspace.py: workspaces A and B, the settings and workspaces tables and the raw bucket in moto), with the handler's own scope, gate, archive, S3 delete (`design_logo.delete_previews`, `design_icons.stored_icon_keys`) and audit put. The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, statuses and audit fields are the test's literals or objects and rows read back from moto, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
