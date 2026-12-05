---
item: 7.322.00
test: voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_an_event_naming_a_workspace_never_captures_the_deployments_reference
digest: 9c7e47d3c077661778549ac190472d995ed21964df00d67a7f05ffe47e907e3c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_an_event_naming_a_workspace_never_captures_the_deployments_reference
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The capture reads the reference in the deployment's scope whatever the event names. In the scratch tree:

```diff
--- a/voc-datalake/lambda/design_capture/capture_worker.py
+++ b/voc-datalake/lambda/design_capture/capture_worker.py
@@ -327,1 +327,1 @@
-    item = company_context.get_reference(deps.table, ref_id, workspace=workspace)
+    item = company_context.get_reference(deps.table, ref_id, workspace=None)
```

## Red

```
_ TestAWorkspacesWebsiteReference.test_an_event_naming_a_workspace_never_captures_the_deployments_reference _
<scratch>/voc-datalake/lambda/design_capture/test_design_capture_worker.py:491: in test_an_event_naming_a_workspace_never_captures_the_deployments_reference
    assert result == {'status': 'skipped'}
E   AssertionError: assert {'status': 'ready'} == {'status': 'skipped'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'skipped'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_an_event_naming_a_workspace_never_captures_the_deployments_reference
============================== 1 failed in 0.69s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_an_event_naming_a_workspace_never_captures_the_deployments_reference
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

## Reasons

- **tests_item**: an event naming W for an id only the deployment has is skipped: the deployment's reference stays pending and no object is written.
- **real_path**: voc-design-capture's own `run_capture` with its `CaptureDeps` (a fake browser kit and image summariser, the settings table and the raw bucket in moto), so its own target read, logo and icon stores and outcome record run in the scope the event names.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys and prefixes are the test's literals or rows and objects read back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto and fakes, in process).
- **runs_in_gate**: a `test_` method of a `Test` class in `lambda/design_capture/` under the testpaths, with no skip mark.
