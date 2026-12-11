---
item: 7.311.00
test: voc-datalake/lambda/shared/test/test_request_workspace.py::test_an_elevation_cached_by_another_route_never_reaches_a_route_without_elevation
digest: 7e73271f0664897573c6c6d026bddf80571bd256183d1ce1e3c2e651c4f56a63
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 688a5a0a4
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

The membership cache never serves an elevated context to a route without elevation (a fix, found in E1's review
and confirmed by its evaluator): `shared/workspace.py` `resolve_workspace` takes `elevate`, and a non-elevating
caller counts as no platform admin in the cache key and in the load. So a non-member platform admin's elevated
context, cached in a warm container by an elevating route, never reaches an `elevate=False` route (which answers the
one 404), and a viewer-member platform admin's plain membership, cached without elevation, never keeps an elevating
route from entering as the elevated admin.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_request_workspace.py::test_an_elevation_cached_by_another_route_never_reaches_a_route_without_elevation
```

Every run below is this command, run from the root of a scratch tree checked out at b14d161ff (since amended into 435a9eb58; its parent, d6cd77b40, the sha recorded) (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The fix reverted: a platform admin counts as one in the cache key whatever the route's `elevate`. (Refitted at train 47's (A), 688a5a0a4: resolve_workspace renamed `platform_admin` to `elevation_candidate`; `elevate and` is dropped from it as before, so a cached elevation reaches a non-elevating route.) In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace.py
+++ b/voc-datalake/lambda/shared/workspace.py
@@ -342,1 +342,1 @@
-    elevation_candidate = elevate and is_platform_admin(event) and not delegated
+    elevation_candidate = is_platform_admin(event) and not delegated
```

## Red

```
_ test_an_elevation_cached_by_another_route_never_reaches_a_route_without_elevation _
<scratch>/voc-datalake/lambda/shared/test/test_request_workspace.py:150: in test_an_elevation_cached_by_another_route_never_reaches_a_route_without_elevation
    with patch('shared.platform_admin_gate.get_cognito_idp_client') as cognito, pytest.raises(NotFoundError):
                                                                                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE NotFoundError
FAILED <scratch>/voc-datalake/lambda/shared/test/test_request_workspace.py::test_an_elevation_cached_by_another_route_never_reaches_a_route_without_elevation
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_request_workspace.py::test_an_elevation_cached_by_another_route_never_reaches_a_route_without_elevation
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

## Reasons

- **tests_item**: a non-member platform admin's elevated context, cached by an elevating route, is never served to an `elevate=False` route of the same warm container: that one answers the one 404, with no live check.
- **real_path**: `shared/request_workspace.request_workspace` and the resolver behind it over moto's workspaces table,
  with the module's own warm cache (`_MEMBERSHIPS`) shared by both calls, as in one container. Only the Cognito
  client of the live platform-admin check is faked (the edge).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected 404, roles and flags are the test's literals, not values the resolver computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
