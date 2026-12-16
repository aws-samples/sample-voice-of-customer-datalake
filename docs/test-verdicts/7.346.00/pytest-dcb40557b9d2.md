---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them
digest: fc2ee2431b9a122c42ff8ede0c2d4798e781541478d4b7d58ded45c78e79585f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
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

3h-M2 #5 and #6: the migration's copy into default of a person's objectives (`USERCTX#{sub}` / `config` only; their preferences stay the deployment's) and of the participants (people, address guards, lists and memberships, their listing index rewritten), each partition listed in its store's own index before its rows (the listing-row hook), and a row the index cannot take refusing the step before any write; a project's links are left for the projects' copy.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them
```

## Break

A person's objectives are listed under the source key, not their sub (`_objectives_listing`'s `sk`). In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte. The operator's migration code under voc-datalake/scripts/workspaces/.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -442,7 +442,7 @@
     """A person's objectives (``USERCTX#{sub}`` / ``config``) are listed in ``WS#{d}#USERCTX_SUBS`` / ``{sub}``, the
     key shared/company_context.py ``put_my_context`` writes (shared/ws_repo.py ``user_context_owners_pk``)."""
     sub = str(item['pk']).removeprefix('USERCTX#')
-    return _listing_row({'pk': user_context_owners_pk(WorkspaceScope(ws)), 'sk': sub}, item, at)
+    return _listing_row({'pk': user_context_owners_pk(WorkspaceScope(ws)), 'sk': str(item['pk'])}, item, at)
 
 
 def watermark_parts(source: str) -> tuple[str, str] | None:
```

## Red

```
____ test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them ____
<scratch>/voc-datalake/lambda/shared/test/test_migration_copy_listings.py:45: in test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them
    assert put == [{'pk': f'WS#{WS}#USERCTX_SUBS', 'sk': 'sub-ada', 'migrated_from': {'pk': 'USERCTX#sub-ada'},
E   AssertionError: assert [{'pk': 'WS#w...30:00+00:00'}] == [{'pk': 'WS#w...30:00+00:00'}]
E     
E     At index 0 diff: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#USERCTX_SUBS', 'sk': 'USERCTX#sub-ada', 'migrated_from': {'pk': 'USERCTX#sub-ada'}, 'migrated_at': '2026-12-05T08:30:00+00:00'} != {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#USERCTX_SUBS', 'sk': 'sub-ada', 'migrated_from': {'pk': 'USERCTX#sub-ada'}, 'migrated_at': '2026-12-05T08:30:00+00:00'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them
============================== 1 failed in 0.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.67s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

## Reasons

A person's objectives are listed by their sub, the key `put_my_context` writes. Red when the source key is used.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved this test's digest and the lines its recorded break changed): the break remade on today's code, the same change, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.346.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.346.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.346.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.346.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
