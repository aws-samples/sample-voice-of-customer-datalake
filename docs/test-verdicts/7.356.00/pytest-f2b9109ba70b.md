---
item: 7.356.00
test: voc-datalake/lambda/api/test/test_project_objects_workspace.py::test_a_workspace_prototype_documents_url_is_its_own_path_through_the_projects_layer
digest: 4945f1a212a07c606d85f4ac8ba8d0c0432c219a18b4945e795432323503e5d5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's prototypes are served on their own path (3h-S7's serving, of docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_objects_workspace.py::test_a_workspace_prototype_documents_url_is_its_own_path_through_the_projects_layer
```

## Break

A workspace's prototype URL is built on the deployment's path: the base `…/{scoped_object_key(workspace, 'prototypes')}` made `…/prototypes` in `shared/prototypes.py`. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototypes.py b/voc-datalake/lambda/shared/prototypes.py
--- a/voc-datalake/lambda/shared/prototypes.py
+++ b/voc-datalake/lambda/shared/prototypes.py
@@ -100,6 +100,6 @@
     if workspace is not None:
         if not base.endswith(_CDN_PROTOTYPES_SUFFIX):
             return None  # a URL not shaped as the stack writes it: never a guessed path
-        base = f'{base.removesuffix(_CDN_PROTOTYPES_SUFFIX)}/{scoped_object_key(workspace, "prototypes")}'
+        base = f'{base.removesuffix(_CDN_PROTOTYPES_SUFFIX)}/prototypes' if scoped_object_key(workspace, "prototypes") else base
     # A workspace's prototype by its scope, whatever the URL looks like (7.615.00; sign_url also caps a /ws/ path).
     return sign_url(f"{base}/{project_id}/{tail}", ttl_seconds=None if workspace is None else WORKSPACE_LINK_SECONDS)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_objects_workspace.py F         [100%]
voc-datalake/lambda/api/test/test_project_objects_workspace.py:213: in test_a_workspace_prototype_documents_url_is_its_own_path_through_the_projects_layer
E   AssertionError: assert 'https://cdn....id/doc_1.html' == 'https://cdn....id/doc_1.html'
E     
E     - https://cdn.example.com/ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_shared_id/doc_1.html
E     ?                        ---------------------------------
E     + https://cdn.example.com/prototypes/proj_shared_id/doc_1.html
FAILED voc-datalake/lambda/api/test/test_project_objects_workspace.py::test_a_workspace_prototype_documents_url_is_its_own_path_through_the_projects_layer
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `prototypes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_objects_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_objects_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_objects_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

## Reasons

What it asserts: 3h-S7: what every projects answer that names a prototype goes through (``projects._with_signed_prototype_url``: the project's documents, a save, Back to vN, a duplicate) signs a workspace's S3-backed prototype on its ``/ws/{ws}/prototypes/`` path and the deployment's on ``/prototypes/``, a stored URL never trusted. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: a workspace's prototype URL is built on the deployment's path: the base `…/{scoped_object_key(workspace, 'prototypes')}` made `…/prototypes` in `shared/prototypes.py`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19), for its own evaluator, voc-eval3: train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
