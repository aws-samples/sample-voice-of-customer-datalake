---
item: 7.536.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_route_that_does_not_say_it_is_a_public_read_is_refused_there
digest: b0f1980807963ce78a727f594938c12f3e87aa011c06ccbaaecbd96ec8d4de30
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 1745a8fdfcb99795c833856f5bb036d979acc1d7
tree: 091c182ff00887fee02750d2e6244799a5db9e7d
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

A route's opt-in never reaches the public board page's scope, so the board reads are refused there too. (Refitted at train 47's last records, 7bbe541a2: 7.557.00 hands `_page_scope` the route's `public_write` too; the break is the same, `public_read` forced off.)

```diff
--- a/voc-datalake/lambda/shared/feature_boards_access.py
+++ b/voc-datalake/lambda/shared/feature_boards_access.py
@@ -220,1 +220,1 @@
-        return _page_scope(event, viewer, context, public_read=public_read, public_write=public_write)
+        return _page_scope(event, viewer, context, public_read=False, public_write=public_write)
```

## Red

```
_____ test_a_route_that_does_not_say_it_is_a_public_read_is_refused_there ______
<scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:340: in test_a_route_that_does_not_say_it_is_a_public_read_is_refused_there
    assert call('GET', '/feature-requests/boards', headers=_in('acme'))[0] == 200
E   assert 400 == 200
FAILED <scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_route_that_does_not_say_it_is_a_public_read_is_refused_there
============================== 1 failed in 2.01s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_a_route_that_does_not_say_it_is_a_public_read_is_refused_there
============================== 1 passed in 2.34s ===============================
```

```
============================== 1 passed in 2.27s ===============================
```

```
============================== 1 passed in 2.02s ===============================
```

## Reasons

- **Tests the item.** A route that does not say it is a public read is refused there.
- **Real path.** The real boards API (lambda/shared/feature_boards_access.py and the board route modules) called through its handler as API Gateway calls it, the tables on moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a route's opt-in never reaches the public board page's scope, so the board reads are refused there too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 39 as 7.536.00 (at b00a9ee68, tree ce31f891), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 44 (at 3fe4e1720) as 7.536.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.536.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.536.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.536.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
