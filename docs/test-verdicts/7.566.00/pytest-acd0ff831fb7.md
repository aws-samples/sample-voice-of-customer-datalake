---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_after_the_move_each_is_refused_without_a_header_409_and_goes_on_with_one[PUT-radar-settings-exa-key]
digest: 371838f0e0e164ce6f978a17c58ce5935b4e2bf5cd3eb526ff6506c9bc527cd7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split, slice A (7.580.00, landed as 7.566.00; voc-mp-d, M3-2's precondition (e4)): after the cut-over's move,
a moved route naming no workspace answers a non-retryable 409 `workspace_required`, the shared routes stay allowed, and
each route's placement is one table line.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_after_the_move_each_is_refused_without_a_header_409_and_goes_on_with_one[PUT-radar-settings-exa-key]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

PUT /radar/settings/exa-key is placed shared after the move, so it writes the deployment's key with no header. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/deployment_freeze_routes.py
+++ b/voc-datalake/lambda/shared/deployment_freeze_routes.py
@@ -504,1 +504,2 @@
-_SHARED_KEYS: Final = frozenset(route for routes in SHARED_AFTER_THE_MOVE.values() for route in routes)
+SHARED_AFTER_THE_MOVE['radar_exa_routes.py'] = _place("a workspace's own Radar Exa key", _AGG, 'settings', 'PUT /radar/settings/exa-key')
+_SHARED_KEYS: Final = frozenset(route for routes in SHARED_AFTER_THE_MOVE.values() for route in routes)
```

## Red

```
_ test_after_the_move_each_is_refused_without_a_header_409_and_goes_on_with_one[PUT-radar-settings-exa-key] _
<scratch>/voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py:182: in test_after_the_move_each_is_refused_without_a_header_409_and_goes_on_with_one
    assert (status, body.get('code'), retry_after) == (409, 'workspace_required', None)
E   AssertionError: assert (404, None, None) == (409, 'worksp...quired', None)
E     
E     At index 0 diff: 404 != 409
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_after_the_move_each_is_refused_without_a_header_409_and_goes_on_with_one[PUT-radar-settings-exa-key]
============================== 1 failed in 0.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_after_the_move_each_is_refused_without_a_header_409_and_goes_on_with_one[PUT-radar-settings-exa-key]
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

## Reasons

- **tests_item**: After the move, no header: (409, workspace_required, no Retry-After), its scope never resolved; with MARKED it goes on (404 at the stand-in).
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
