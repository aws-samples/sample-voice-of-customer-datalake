---
item: 7.322.00
test: voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_an_event_naming_a_workspace_never_captures_the_deployments_reference
digest: 12d5bd9aae3e6ab794fc99060b80edeaaa2e24255271305d6aa22bcab230e4ea
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: b737a8ada
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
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

The capture reads the reference in the deployment's scope whatever the event names. In the scratch tree:.

```diff
diff --git a/voc-datalake/lambda/design_capture/capture_worker.py b/voc-datalake/lambda/design_capture/capture_worker.py
--- a/voc-datalake/lambda/design_capture/capture_worker.py
+++ b/voc-datalake/lambda/design_capture/capture_worker.py
@@ -331,7 +331,7 @@
 
 def _target(deps: CaptureDeps, ref_id: object, workspace: WorkspaceScope | None) -> dict | None:
     """The website reference to capture, read in the scope the event names (another scope's id reads as none)."""
-    item = company_context.get_reference(deps.table, ref_id, workspace=workspace)
+    item = company_context.get_reference(deps.table, ref_id, workspace=None)
     if not item or item.get('kind') != 'website' or item.get('status') not in PROCESSABLE_STATUSES:
         return None
     return item
```

## Red

```
collected 1 item
voc-datalake/lambda/design_capture/test_design_capture_worker.py F       [100%]
voc-datalake/lambda/design_capture/test_design_capture_worker.py:493: in test_an_event_naming_a_workspace_never_captures_the_deployments_reference
E   AssertionError: assert {'status': 'ready'} == {'status': 'skipped'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'skipped'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/design_capture/test_design_capture_worker.py::TestAWorkspacesWebsiteReference::test_an_event_naming_a_workspace_never_captures_the_deployments_reference
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `capture_worker.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/design_capture/test_design_capture_worker.py .       [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/design_capture/test_design_capture_worker.py .       [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/design_capture/test_design_capture_worker.py .       [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

## Reasons

- **tests_item**: an event naming W for an id only the deployment has is skipped: the deployment's reference stays pending and no object is written.
- **real_path**: voc-design-capture's own `run_capture` with its `CaptureDeps` (a fake browser kit and image summariser, the settings table and the raw bucket in moto), so its own target read, logo and icon stores and outcome record run in the scope the event names.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys and prefixes are the test's literals or rows and objects read back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto and fakes, in process).
- **runs_in_gate**: a `test_` method of a `Test` class in `lambda/design_capture/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): 7.341.00 (voc-mp-i's follow-ups 2) changed this test's file (its cases, helpers and two fixed tests), so its digest moved; its assertions are unchanged. 7.341.00 rewrote the code around the recorded break, so the same change was made again on today's code; the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.623.00 (at b737a8ada, tree febaa49f): train 7.623.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
