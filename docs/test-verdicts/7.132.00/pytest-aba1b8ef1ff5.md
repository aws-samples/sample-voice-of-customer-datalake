---
item: 7.132.00
test: voc-datalake/lambda/auth/test/test_board_triggers_workspace.py::test_a_link_kept_in_an_active_workspace_admits_its_audience
digest: 8375e32caa42a784b8a7e9aaa45775f425f86916ba580fc5d2a3b6249d35c7eb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A document's review link and its reviewers take the request's workspace (3h-S5 part 2): with the seam on, a member makes, reads and revokes the link of their workspace's document there only (the deployment keeps a routing row naming the workspace); a reviewer opening a workspace's link reads and comments on that workspace's document only, and only while the workspace is active; a link of a workspace being deleted is gone before its row is read; the board's sign-up trigger admits a workspace link's audience only while the workspace is active, reading the link from that workspace. With the seam off, as in every deployment until the flip, every link is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/auth/test/test_board_triggers_workspace.py::test_a_link_kept_in_an_active_workspace_admits_its_audience
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to
voc-mp-i's working tree (the change unstaged on c9f771fc1; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

The board's sign-up trigger refuses every routing row again (as before this release).

```diff
diff --git a/voc-datalake/lambda/auth/board_triggers.py b/voc-datalake/lambda/auth/board_triggers.py
--- a/voc-datalake/lambda/auth/board_triggers.py
+++ b/voc-datalake/lambda/auth/board_triggers.py
@@ -174,7 +174,7 @@
     item = get_projects_table().get_item(Key=share_key(share_id), ConsistentRead=True).get('Item')
     share, workspace_id = routing_of(item)
     if workspace_id is not None:
-        if not _workspace_active(workspace_id):
+        if True:
             logger.info("Board sign-up refused: the review link's workspace is not active")
             return False
         routed = get_projects_table().get_item(Key=workspace_link_key(share_id, workspace_id),
```

## Red

```
collected 1 item
voc-datalake/lambda/auth/test/test_board_triggers_workspace.py F         [100%]
voc-datalake/lambda/auth/test/test_board_triggers_workspace.py:118: in test_a_link_kept_in_an_active_workspace_admits_its_audience
E   assert False
E    +  where False = _admitted()
FAILED voc-datalake/lambda/auth/test/test_board_triggers_workspace.py::test_a_link_kept_in_an_active_workspace_admits_its_audience
========================= 1 failed, 1 warning in 0.41s =========================
```

## Green

After `board_triggers.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/auth/test/test_board_triggers_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/auth/test/test_board_triggers_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/auth/test/test_board_triggers_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

## Reasons

- **Tests the item.** A link kept in an active workspace must admit its audience at sign-up, reading the link from that workspace. Broken, nobody is admitted (line 118).
- **Real path.** The routes run end to end over a moto table (the store edge), the seam's `RESOLVE` turned on by the
  fixture; the trigger runs its handler over moto tables; the key test compares the product's own functions.
- **Not a tautology.** Statuses, keys and rows are literals or read back from the tables.
- **Stable.** Green 3/3 after the restore (and the seven suites of this change, 200 passed, before the breaks); no
  clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.132.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
