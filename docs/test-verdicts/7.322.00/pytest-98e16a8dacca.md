---
item: 7.322.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_website_reference_is_handed_to_the_capture_naming_the_workspace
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

Company context per workspace, part 2b, its third slice, behind the projects' switch (`RESOLVE`): a workspace's website
references and its repository references' logo render, read, stored and recorded by voc-design-capture in the
workspace the event names.
- A workspace's website reference is added and refreshed there (nothing of the design system is refused in a
  workspace any more): its capture's event names the request's workspace (`workspace_payload`, from the resolved
  membership).
- The capture reads the reference in that scope only (another scope's id reads as none, and the event is skipped),
  stores its logo preview and icons under the workspace's `ws/{ws}/company-context/design/`, and records the outcome
  on the workspace's row. The repository logo's render event names the scope too, and the render reads, stores and
  writes there.
- A design worker's Bedrock calls and log lines are counted to the event's scope (`attributed_event_scope`; a
  malformed field: to no one).
- The capture role may put one workspace id's `logo_preview_*` and `icons_*`, and read and update its design-system
  partition (`StringLike`, one id in the pattern).
- With the switch off, the deployment's references, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_website_reference_is_handed_to_the_capture_naming_the_workspace
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The capture's (and the settings worker's) event no longer names the request's workspace. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1870,1 +1870,1 @@
-    payload = workspace_payload({'action': action, 'ref_id': ref_id, **payload_fields()}, scope.context)
+    payload = workspace_payload({'action': action, 'ref_id': ref_id, **payload_fields()}, None)
```

## Red

```
_ test_a_workspaces_website_reference_is_handed_to_the_capture_naming_the_workspace _
<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py:314: in test_a_workspaces_website_reference_is_handed_to_the_capture_naming_the_workspace
    assert (function, payload['action'], payload['ref_id'], payload['workspace_id']) == (
                                                            ^^^^^^^^^^^^^^^^^^^^^^^
E   KeyError: 'workspace_id'
FAILED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_website_reference_is_handed_to_the_capture_naming_the_workspace
============================== 1 failed in 1.08s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_website_reference_is_handed_to_the_capture_naming_the_workspace
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

## Reasons

- **tests_item**: A's admin refreshing A's website reference answers 202 and invokes voc-design-capture with `design_capture`, the reference id and A's workspace id.
- **real_path**: the settings Lambda's own `POST /settings/design-system/references/{id}/refresh` through its Powertools app (the company-context world of test_company_context_workspace.py: workspaces A and B, the settings and workspaces tables and the raw bucket in moto), with the handler's own scope, gate, refresh and invoke (the invoke itself a recorded mock). The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own check (Red: the event has no `workspace_id`, a KeyError at the test's own read of it).
- **not_tautology**: the expected keys, statuses and audit fields are the test's literals or objects and rows read back from moto, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto and fakes, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
