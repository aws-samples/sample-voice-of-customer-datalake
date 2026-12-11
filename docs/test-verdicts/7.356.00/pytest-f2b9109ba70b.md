---
item: 7.356.00
test: voc-datalake/lambda/api/test/test_project_objects_workspace.py::test_a_workspace_prototype_documents_url_is_its_own_path_through_the_projects_layer
digest: 338412a528a88b782e1e5909fb1c3ddff20f4e89e0dc9a291eb13d9df6df9d5e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
index fde10f0e3..03698f8e9 100644
--- a/voc-datalake/lambda/shared/prototypes.py
+++ b/voc-datalake/lambda/shared/prototypes.py
@@ -100,5 +100,5 @@ def _signed_prototype_path(project_id: str, tail: str, cdn_url: str | None, *,
     if workspace is not None:
         if not base.endswith(_CDN_PROTOTYPES_SUFFIX):
             return None  # a URL not shaped as the stack writes it: never a guessed path
-        base = f'{base.removesuffix(_CDN_PROTOTYPES_SUFFIX)}/{scoped_object_key(workspace, "prototypes")}'
+        base = f'{base.removesuffix(_CDN_PROTOTYPES_SUFFIX)}/prototypes' if scoped_object_key(workspace, "prototypes") else base
     return sign_url(f"{base}/{project_id}/{tail}")
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_workspace_prototype_documents_url_is_its_own_path_through_the_projects_layer _
voc-datalake/lambda/api/test/test_project_objects_workspace.py:213: in test_a_workspace_prototype_documents_url_is_its_own_path_through_the_projects_layer
    assert in_a.get('prototype_url') == f'https://cdn.example.com/ws/{A.ws}/prototypes/{PROJECT}/doc_1.html'
E   AssertionError: assert 'https://cdn....id/doc_1.html' == 'https://cdn....id/doc_1.html'
E     
E     - https://cdn.example.com/ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_shared_id/doc_1.html
E     ?                        ---------------------------------
E     + https://cdn.example.com/prototypes/proj_shared_id/doc_1.html
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_project_objects_workspace.py::test_a_workspace_prototype_documents_url_is_its_own_path_through_the_projects_layer
============================== 1 failed in 0.53s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_objects_workspace.py .         [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_objects_workspace.py .         [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_objects_workspace.py .         [100%]

============================== 1 passed in 0.49s ===============================
```

## Reasons

What it asserts: 3h-S7: what every projects answer that names a prototype goes through (``projects._with_signed_prototype_url``: the project's documents, a save, Back to vN, a duplicate) signs a workspace's S3-backed prototype on its ``/ws/{ws}/prototypes/`` path and the deployment's on ``/prototypes/``, a stored URL never trusted. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: a workspace's prototype URL is built on the deployment's path: the base `…/{scoped_object_key(workspace, 'prototypes')}` made `…/prototypes` in `shared/prototypes.py`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
