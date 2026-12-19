---
item: 7.322.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_website_reference_is_handed_to_the_capture_naming_the_workspace
digest: 33092a239e596edcd0f5448d353281a310b383384acaa64a0ced1e9a1e7b956a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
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

(Refitted to the code as it is now, the same rule: The capture's (and the settings worker's) event no longer names the request's workspace: it keeps its workspace_id key but names none (None), so the test's own comparison with WS_A fails.) The capture's (and the settings worker's) event no longer names the request's workspace. In the scratch tree:.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1872,6 +1872,7 @@
     # The event names the request's workspace, from its resolved membership (the capture reads and writes there too
     # since part 2b's third slice).
     payload = workspace_payload({'action': action, 'ref_id': ref_id, **payload_fields()}, scope.context)
+    payload = {**payload, 'workspace_id': None}  # voc-eval3 break
     if not function_name:
         _record_refresh_start_failure(table, ref_id, RuntimeError.__name__, workspace)
         return
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_design_objects_workspace.py F          [100%]
voc-datalake/lambda/api/test/test_design_objects_workspace.py:315: in test_a_workspaces_website_reference_is_handed_to_the_capture_naming_the_workspace
E   AssertionError: assert ('voc-design-...0000a9', None) == ('voc-design-...X2Y4A5B6C7D8')
E     
E     At index 3 diff: None != 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_website_reference_is_handed_to_the_capture_naming_the_workspace
========================= 1 failed, 1 warning in 0.98s =========================
```

## Green

After `settings_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

## Reasons

- **tests_item**: A's admin refreshing A's website reference answers 202 and invokes voc-design-capture with `design_capture`, the reference id and A's workspace id.
- **real_path**: the settings Lambda's own `POST /settings/design-system/references/{id}/refresh` through its Powertools app (the company-context world of test_company_context_workspace.py: workspaces A and B, the settings and workspaces tables and the raw bucket in moto), with the handler's own scope, gate, refresh and invoke (the invoke itself a recorded mock). The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own check (Red: the event has no `workspace_id`, a KeyError at the test's own read of it).
- **not_tautology**: the expected keys, statuses and audit fields are the test's literals or objects and rows read back from moto, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto and fakes, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): 7.341.00 (voc-mp-i's follow-ups 2) changed this test's file (its cases, helpers and two fixed tests), so its digest moved; its assertions are unchanged. 7.341.00 rewrote the code around the recorded break, so the same change was made again on today's code; the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.322.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8), for its own evaluator, voc-eval2: train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
