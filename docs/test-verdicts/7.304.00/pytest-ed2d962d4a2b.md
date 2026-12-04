---
item: 7.304.00
test: voc-datalake/lambda/api/test/test_workspace_avatar_skip.py::test_a_workspaces_persona_is_generated_in_its_workspace
digest: 87a02b9d768502b27cc6bfa02f917e91cc29d000005f4ca0628fae2debeefe2a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: bd21202f1
tree: 3ae5d0e2a8d959c2621b13a0e28d46780a93aae7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's persona avatars are made, served and regenerated in that workspace (3h-S6), behind the projects seam.
- Both regenerate routes (`AVATAR_ROUTES`: a project persona's and a library persona's) check the persona in the
  request's scope and start its assist job there; the worker regenerates in the job's workspace: the persona read,
  the new image under that workspace's own `ws/{ws}/avatars/`, the row's update, the superseded images' sweep and
  the signed URL.
- A workspace's avatar is signed only for a reader of that workspace, as `https://{cdn}/ws/{ws}/avatars/...`, the path
  the distribution's `/ws/{one id}/avatars/*` behaviour serves signed; any other scope's key gives no URL.
- A workspace's persona generation and import make their avatars there too (the skip before 3h-S6 is lifted), and
  the chat context signs a workspace's own avatars for the assistant, which never signs one itself.
- With the projects' switch off (`RESOLVE` off, as in production until the flip) both routes are the deployment's
  whatever the header, and no job names a workspace, exactly as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspace_avatar_skip.py::test_a_workspaces_persona_is_generated_in_its_workspace
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The skip before 3h-S6 is put back: a workspace's persona gets no avatar. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -357,2 +357,4 @@
     """
-    return _generate_persona_avatar(persona_data, s3_bucket, project_id, workspace=workspace)
+    if workspace is not None:
+        return {}
+    return _generate_persona_avatar(persona_data, s3_bucket, project_id, workspace=workspace)
```

## Red

```
___________ test_a_workspaces_persona_is_generated_in_its_workspace ____________
<scratch>/voc-datalake/lambda/api/test/test_workspace_avatar_skip.py:27: in test_a_workspaces_persona_is_generated_in_its_workspace
    generator.assert_called_once_with(PERSONA, 'bucket', 'p1', workspace=WorkspaceScope(WS))
E   AssertionError: Expected 'mock' to be called once. Called 0 times.
FAILED <scratch>/voc-datalake/lambda/api/test/test_workspace_avatar_skip.py::test_a_workspaces_persona_is_generated_in_its_workspace
============================== 1 failed in 0.58s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_workspace_avatar_skip.py::test_a_workspaces_persona_is_generated_in_its_workspace
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

## Reasons

- **tests_item**: a workspace's persona's avatar is asked for once, from the image generator, with the workspace's scope, and its answer is returned.
- **real_path**: `api/projects.generate_persona_avatar` itself, the wrapper every caller uses, with only the image generator behind it faked (the edge).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys, prefixes, URLs and rows are the test's literals (each scope's
  persona and key name it) or rows and objects read back from moto, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
