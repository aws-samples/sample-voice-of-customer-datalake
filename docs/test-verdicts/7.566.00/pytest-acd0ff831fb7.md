---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_after_the_move_each_is_refused_without_a_header_409_and_goes_on_with_one[PUT-radar-settings-exa-key]
digest: 0e7a67d31edaaa609d69312031e200bb164e5b6e2c9c1d8276889c0fff715d7c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
diff --git a/voc-datalake/lambda/shared/deployment_freeze_routes.py b/voc-datalake/lambda/shared/deployment_freeze_routes.py
--- a/voc-datalake/lambda/shared/deployment_freeze_routes.py
+++ b/voc-datalake/lambda/shared/deployment_freeze_routes.py
@@ -507,6 +507,7 @@
         'agents steps in default', 'voc-agents', 'plans', 'POST /agents/plans', flow='agents'),
 }
 
+SHARED_AFTER_THE_MOVE['radar_exa_routes.py'] = _place("a workspace's own Radar Exa key", _AGG, 'settings', 'PUT /radar/settings/exa-key')
 _SHARED_KEYS: Final = frozenset(route for routes in SHARED_AFTER_THE_MOVE.values() for route in routes)
 _MOVED_EVEN: Final = {route: placement for routes in MOVED_EVEN_WITH_A_HEADER.values()
                       for route, placement in routes.items()}
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py F    [100%]
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py:182: in test_after_the_move_each_is_refused_without_a_header_409_and_goes_on_with_one
E   AssertionError: assert (404, None, None) == (409, 'worksp...quired', None)
E     
E     At index 0 diff: 404 != 409
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_after_the_move_each_is_refused_without_a_header_409_and_goes_on_with_one[PUT-radar-settings-exa-key]
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `deployment_freeze_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: After the move, no header: (409, workspace_required, no Retry-After), its scope never resolved; with MARKED it goes on (404 at the stand-in).
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
