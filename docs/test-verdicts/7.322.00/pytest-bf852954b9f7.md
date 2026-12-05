---
item: 7.322.00
test: voc-datalake/lambda/design_capture/test_inline_and_github_svg_logo.py::TestAWorkspacesGithubSvgLogo::test_it_is_drawn_and_recorded_in_the_workspace_never_the_deployment
digest: b334ca381e1ae62627bd626139ea6f5466d27dbc6c9f1b9d91cd0da8fe6e3a2c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/design_capture/test_inline_and_github_svg_logo.py::TestAWorkspacesGithubSvgLogo::test_it_is_drawn_and_recorded_in_the_workspace_never_the_deployment
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The render stores a workspace's drawn logo under the deployment's prefix. In the scratch tree:

```diff
--- a/voc-datalake/lambda/design_capture/logo_job.py
+++ b/voc-datalake/lambda/design_capture/logo_job.py
@@ -137,1 +137,1 @@
-                                         workspace=request.workspace)
+                                         workspace=None)
```

## Red

```
_ TestAWorkspacesGithubSvgLogo.test_it_is_drawn_and_recorded_in_the_workspace_never_the_deployment _
<scratch>/voc-datalake/lambda/design_capture/test_inline_and_github_svg_logo.py:185: in test_it_is_drawn_and_recorded_in_the_workspace_never_the_deployment
    assert own['extracted_design']['logo']['preview_key'] == (
E   AssertionError: assert 'company-cont...3456789ab.png' == 'ws/ws_01JC3Q...3456789ab.png'
E     
E     - ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/company-context/design/logo_preview_ref_0123456789ab.png
E     ? ---------------------------------
E     + company-context/design/logo_preview_ref_0123456789ab.png
FAILED <scratch>/voc-datalake/lambda/design_capture/test_inline_and_github_svg_logo.py::TestAWorkspacesGithubSvgLogo::test_it_is_drawn_and_recorded_in_the_workspace_never_the_deployment
============================== 1 failed in 1.90s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/design_capture/test_inline_and_github_svg_logo.py::TestAWorkspacesGithubSvgLogo::test_it_is_drawn_and_recorded_in_the_workspace_never_the_deployment
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

## Reasons

- **tests_item**: a render event naming W, with the same reference id in W and in the deployment, draws and records the logo on W's row (its preview under `ws/{W}/company-context/design/`), leaves the deployment's row without a logo, and writes every object under `ws/{W}/`.
- **real_path**: voc-design-capture's own `logo_job.run_logo_render` on a real `render_event` (a fake browser kit that answers the drawn PNG; the settings table and the raw bucket in moto), so its own read, store and row update run in the scope the event names.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys and prefixes are the test's literals or rows and objects read back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto and fakes, in process).
- **runs_in_gate**: a `test_` method of a `Test` class in `lambda/design_capture/` under the testpaths, with no skip mark.
