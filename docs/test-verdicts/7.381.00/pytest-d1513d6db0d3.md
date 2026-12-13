---
item: 7.381.00
test: voc-datalake/lambda/api/test/test_engineering_settings_workspace.py::test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs[POST /agents/engineering/runs]
digest: 5659eba50a6e8c011b52612d13d65e1ce009cc4ec8bcad7b21ba834af6c10992
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-l/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, slice 3g3-c (c1) of the project plan: the hard cap and the setup guide become a workspace's own, behind the projects seam.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_engineering_settings_workspace.py::test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs[POST /agents/engineering/runs]'
```

## Break

In `lambda/shared/engineering_workspace.py`, `` made `('POST', '/agents/engineering/runs'),`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/engineering_workspace.py b/voc-datalake/lambda/shared/engineering_workspace.py
index 8c8281fe4..f1817d213 100644
--- a/voc-datalake/lambda/shared/engineering_workspace.py
+++ b/voc-datalake/lambda/shared/engineering_workspace.py
@@ -34,6 +34,7 @@
 MOVED: Final = frozenset({
     ('GET', '/agents/engineering/settings'), ('PUT', '/agents/engineering/settings'),
     ('GET', '/agents/engineering/setup'), ('PUT', '/agents/engineering/setup'),
+    ('POST', '/agents/engineering/runs'),
 })
 #: The engineering family's paths: every ``/agents/engineering/…`` route, the engineering flow templates and a flow's
 #: expansion (cross_workspace_pending.py names each route).
```

## Red

```
_ test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs[POST /agents/engineering/runs] _
<scratch>/voc-datalake/lambda/api/test/test_engineering_settings_workspace.py:165: in test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs
    assert (status, answer.get('code')) == (409, NOT_MOVED_CODE), (claims['sub'], answer)
E   AssertionError: ('sub-wendy', {'success': False, 'error': 'Admin access required'})
E   assert (403, None) == (409, 'not_per_workspace_yet')
E     
E     At index 0 diff: 403 != 409
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_engineering_settings_workspace.py::test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs[POST /agents/engineering/runs]
============================== 1 failed in 1.13s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_engineering_settings_workspace.py::test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs[POST /agents/engineering/runs]
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.90s ===============================
```

## Reasons

A deployment admin starting an engineering run while naming workspace A must get 409 `not_per_workspace_yet` and nothing may be written: the run route has not moved, so acting would touch the deployment's engineering rows from inside a workspace. Real handler and middleware; the status and code are literals. Red on I4, which lets the route through. (Re-judged at train 13's frozen 93eddc019, after its two landing fixes: the same break, red again here.)
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.381.00, taken for voc-eval3/1 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.
