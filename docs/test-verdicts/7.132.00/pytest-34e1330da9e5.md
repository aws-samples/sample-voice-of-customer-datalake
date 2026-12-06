---
item: 7.132.00
test: voc-datalake/lambda/shared/test/test_project_keys.py::test_the_review_link_triggers_key_spellings_are_the_stores
digest: b2899db54c74507fbb45102a2231e6205a60414a86b783900718dbd2ca3bddd0
verdict: ACCEPT
evaluator: voc-eval/245
author: voc-mp-d/author
sha: 43aa2230c
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_project_keys.py::test_the_review_link_triggers_key_spellings_are_the_stores
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to
voc-mp-i's working tree (the change unstaged on c9f771fc1; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

The trigger's spelling of a workspace link's key drops the `#` between the workspace and `DOCSHARE#`.

```diff
diff --git a/voc-datalake/lambda/shared/review_share_audience.py b/voc-datalake/lambda/shared/review_share_audience.py
--- a/voc-datalake/lambda/shared/review_share_audience.py
+++ b/voc-datalake/lambda/shared/review_share_audience.py
@@ -61,7 +61,7 @@
 def workspace_link_key(share_id: str, workspace_id: str) -> dict[str, str]:
     """``WS#{ws}#DOCSHARE#{share_id}`` / ``META``: a link kept in a workspace (shared/project_keys.py
     ``review_link_key`` with that workspace, which a test holds equal)."""
-    return {'pk': f'WS#{workspace_id}#{SHARE_PK_PREFIX}{share_id}', 'sk': SHARE_SK}
+    return {'pk': f'WS#{workspace_id}{SHARE_PK_PREFIX}{share_id}', 'sk': SHARE_SK}
 
 
 def is_share_id(value: object) -> TypeGuard[str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_keys.py F                   [100%]
voc-datalake/lambda/shared/test/test_project_keys.py:141: in test_the_review_link_triggers_key_spellings_are_the_stores
E   AssertionError: assert {'pk': 'WS#ws... 'sk': 'META'} == {'pk': 'WS#ws... 'sk': 'META'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8DOCSHARE#shr_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb'} != {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#DOCSHARE#shr_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_project_keys.py::test_the_review_link_triggers_key_spellings_are_the_stores
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `review_share_audience.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_keys.py .                   [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_keys.py .                   [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_keys.py .                   [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The trigger keeps its own copy of the link and status keys (it bundles no project code); they must be the stores' own spellings (`project_keys.review_link_key`, the workspace META key). Broken, the keys differ (line 141).
- **Real path.** The routes run end to end over a moto table (the store edge), the seam's `RESOLVE` turned on by the
  fixture; the trigger runs its handler over moto tables; the key test compares the product's own functions.
- **Not a tautology.** Statuses, keys and rows are literals or read back from the tables.
- **Stable.** Green 3/3 after the restore (and the seven suites of this change, 200 passed, before the breaks); no
  clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.132.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
