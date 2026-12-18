---
item: 7.304.00
test: voc-datalake/lambda/api/test/test_project_objects_workspace.py::test_a_workspaces_own_avatar_is_signed_on_its_own_path
digest: 4945f1a212a07c606d85f4ac8ba8d0c0432c219a18b4945e795432323503e5d5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_objects_workspace.py::test_a_workspaces_own_avatar_is_signed_on_its_own_path
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace's avatar is signed under the CDN's `/avatars` path instead of at the distribution's root. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/avatar.py
+++ b/voc-datalake/lambda/shared/avatar.py
@@ -645,3 +645,3 @@
     from shared.cloudfront_signing import sign_url
 
-    return sign_url(f'{base.scheme}://{base.netloc}/{key}')
+    return sign_url(f'{base.scheme}://{base.netloc}{base.path}/{key}')
```

## Red

```
____________ test_a_workspaces_own_avatar_is_signed_on_its_own_path ____________
<scratch>/voc-datalake/lambda/api/test/test_project_objects_workspace.py:123: in test_a_workspaces_own_avatar_is_signed_on_its_own_path
    assert avatar.get_avatar_cdn_url(f's3://{BUCKET}/{OWN_AVATAR}', CDN, workspace=A, bucket=BUCKET) == (
E   AssertionError: assert 'https://cdn....g?Signature=s' == 'https://cdn....g?Signature=s'
E     
E     - https://cdn.example.com/ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/avatars/persona_1/bb.jpeg?Signature=s
E     + https://cdn.example.com/avatars/ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/avatars/persona_1/bb.jpeg?Signature=s
E     ?                        ++++++++
FAILED <scratch>/voc-datalake/lambda/api/test/test_project_objects_workspace.py::test_a_workspaces_own_avatar_is_signed_on_its_own_path
============================== 1 failed in 1.68s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_project_objects_workspace.py::test_a_workspaces_own_avatar_is_signed_on_its_own_path
============================== 1 passed in 1.68s ===============================
```

```
============================== 1 passed in 1.67s ===============================
```

```
============================== 1 passed in 1.80s ===============================
```

## Reasons

- **tests_item**: the reader's own avatar is signed as `https://{cdn}/ws/{ws}/avatars/...`, the key itself as the path, with or without a trailing slash on the configured URL.
- **real_path**: `shared/avatar.get_avatar_cdn_url` itself, with only CloudFront's signer faked (the edge).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys, prefixes, URLs and rows are the test's literals (each scope's
  persona and key name it) or rows and objects read back from moto, not values the API computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
