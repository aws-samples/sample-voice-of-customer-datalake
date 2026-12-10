---
item: 7.536.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_route_that_does_not_say_it_is_a_public_read_is_refused_there
digest: 400ea454b19bd886a65a6d840b28f9c3dd6af0628805b465fbca0816058ce293
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 3fe4e1720
tree: ce6e795515e61a649f60569b83625ee5d3213a41
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The feedback boards' follow-ups from 7.514.00 to 7.520.00's reviews (on 7.520.00): a workspace's public board page may make only the calls whose route says it is a public read, and its header never l…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_route_that_does_not_say_it_is_a_public_read_is_refused_there
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 39's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b00a9ee68.

## Break

A route's opt-in never reaches the public board page's scope, so the board reads are refused there too.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_access.py b/voc-datalake/lambda/shared/feature_boards_access.py
--- a/voc-datalake/lambda/shared/feature_boards_access.py
+++ b/voc-datalake/lambda/shared/feature_boards_access.py
@@ -210,7 +210,7 @@
     a public read (``public_read``: default deny)."""
     viewer = board_viewer(event)
     if names_a_board_page(event):
-        return _page_scope(event, viewer, context, public_read=public_read)
+        return _page_scope(event, viewer, context, public_read=False)  # voc-eval break
     if context is not None:
         viewer = replace(viewer, is_admin=viewer.pool == POOL_APP and is_workspace_admin(context))
     return scope_for(viewer, optional_scope(context), workspace_slug='' if context is None else context.slug)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py F   [100%]
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:248: in test_a_route_that_does_not_say_it_is_a_public_read_is_refused_there
E   assert 400 == 200
FAILED voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_route_that_does_not_say_it_is_a_public_read_is_refused_there
========================= 1 failed, 1 warning in 0.92s =========================
```

## Green

After `feature_boards_access.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A route that does not say it is a public read is refused there.
- **Real path.** The real boards API (lambda/shared/feature_boards_access.py and the board route modules) called through its handler as API Gateway calls it, the tables on moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a route's opt-in never reaches the public board page's scope, so the board reads are refused there too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 39 as 7.536.00 (at b00a9ee68, tree ce31f891), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 44 (at 3fe4e1720) as 7.536.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
