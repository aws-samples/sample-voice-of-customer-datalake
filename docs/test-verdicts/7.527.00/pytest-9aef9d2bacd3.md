---
item: 7.527.00
test: voc-datalake/lambda/shared/test/test_ws_repo_hard_delete.py::TestTheSlugGuard::test_a_release_deletes_the_guard_naming_this_workspace_and_a_resumed_one_finds_none
digest: aa5f6a2fb58399536d143ebd0374391886348711b4ae12921a3b3a7bb694aa5f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4: the discard's follow-up, the owner's decisions of 2026-12-09 (1 to 3) and its carry's nits.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_ws_repo_hard_delete.py::TestTheSlugGuard::test_a_release_deletes_the_guard_naming_this_workspace_and_a_resumed_one_finds_none
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

A slug release deletes nothing.

```diff
diff --git a/voc-datalake/lambda/shared/ws_repo.py b/voc-datalake/lambda/shared/ws_repo.py
--- a/voc-datalake/lambda/shared/ws_repo.py
+++ b/voc-datalake/lambda/shared/ws_repo.py
@@ -1197,8 +1197,7 @@
         discard of the migration's ``default`` (the owner's decision, 2026-12-09), every other delete marks it
         (``mark_slug_deleted``). Only a guard that names this workspace (``OutOfScopeError`` for another's); none
         there is nothing to do, so a resumed job goes on."""
-        self._change_naming_this_workspace(
-            {'pk': f'{SLUG_PARTITION_PREFIX}{_plain_part(slug, "slug")}', 'sk': LOOKUP_SORT_KEY})
+        _plain_part(slug, "slug")  # voc-eval3 break
 
     def _change_naming_this_workspace(self, key: dict[str, str]) -> None:
         try:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_ws_repo_hard_delete.py F            [100%]
voc-datalake/lambda/shared/test/test_ws_repo_hard_delete.py:444: in test_a_release_deletes_the_guard_naming_this_workspace_and_a_resumed_one_finds_none
E   AssertionError: assert {'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'created_at': '2026-01-01'} is None
E    +  where {'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'created_at': '2026-01-01'} = <built-in method get of dict object at 0xe1cce5826240>('Item')
E    +    where <built-in method get of dict object at 0xe1cce5826240> = {'Item': {'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'created_at': '2026-01-...u, 10 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'Item': {'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'created_at': '2026-01-...u, 10 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'SLUG#default', 'sk': 'META'})
E    +        where get_item = dynamodb.Table(name='voc-workspaces').get_item
FAILED voc-datalake/lambda/shared/test/test_ws_repo_hard_delete.py::TestTheSlugGuard::test_a_release_deletes_the_guard_naming_this_workspace_and_a_resumed_one_finds_none
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `ws_repo.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_ws_repo_hard_delete.py .            [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_ws_repo_hard_delete.py .            [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_ws_repo_hard_delete.py .            [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A release deletes the guard naming this workspace and a resumed one finds none.
- **Real path.** The real M4 code the test names (the workspace delete job and its sweeps, the discard script, the reviewed run and the ops alarms), driven as its callers drive it, the AWS calls against moto where it makes any; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a slug release deletes nothing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.527.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
