---
item: 7.527.00
test: voc-datalake/lambda/shared/test/test_ws_repo_hard_delete.py::TestTheSlugGuard::test_a_release_deletes_the_guard_naming_this_workspace_and_a_resumed_one_finds_none
digest: 8bbd8b7c07a89af2a5939bb90a58fac3e9f94dbc35b325540eb6ee6fa3b79d74
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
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
E    +  where {'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'created_at': '2026-01-01'} = <built-in method get of dict object at 0xeb0d83191180>('Item')
E    +    where <built-in method get of dict object at 0xeb0d83191180> = {'Item': {'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'created_at': '2026-01-...t, 19 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'Item': {'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'created_at': '2026-01-...t, 19 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'SLUG#default', 'sk': 'META'})
E    +        where get_item = dynamodb.Table(name='voc-workspaces').get_item
FAILED voc-datalake/lambda/shared/test/test_ws_repo_hard_delete.py::TestTheSlugGuard::test_a_release_deletes_the_guard_naming_this_workspace_and_a_resumed_one_finds_none
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `ws_repo.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_ws_repo_hard_delete.py .            [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_ws_repo_hard_delete.py .            [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_ws_repo_hard_delete.py .            [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

## Reasons

- **Tests the item.** A release deletes the guard naming this workspace and a resumed one finds none.
- **Real path.** The real M4 code the test names (the workspace delete job and its sweeps, the discard script, the reviewed run and the ops alarms), driven as its callers drive it, the AWS calls against moto where it makes any; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a slug release deletes nothing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.527.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.527.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.527.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
