---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them
digest: 93b01cab62ba64b9722803bcd5d05865c32bcb8abfeaefdd8add8ff68fe6a180
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 98abe1c1168fd71cfcd6df4c9f2e7b138fbace20
tree: 4e627c849a6d1de034618ed492ec5762aad55473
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
index 530bdccde..8a3e0d435 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -251,7 +251,7 @@ def _objectives_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str,
     """A person's objectives (``USERCTX#{sub}`` / ``config``) are listed in ``WS#{d}#USERCTX_SUBS`` / ``{sub}``, the
     key shared/company_context.py ``put_my_context`` writes (shared/ws_repo.py ``user_context_owners_pk``)."""
     sub = str(item['pk']).removeprefix('USERCTX#')
-    return _listing_row({'pk': user_context_owners_pk(WorkspaceScope(ws)), 'sk': sub}, item, at)
+    return _listing_row({'pk': user_context_owners_pk(WorkspaceScope(ws)), 'sk': str(item['pk'])}, item, at)
 
 
 def watermark_parts(source: str) -> tuple[str, str] | None:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them ____
voc-datalake/lambda/shared/test/test_migration_copy_listings.py:45: in test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them
    assert put == [{'pk': f'WS#{WS}#USERCTX_SUBS', 'sk': 'sub-ada', 'migrated_from': {'pk': 'USERCTX#sub-ada'},
E   AssertionError: assert [{'pk': 'WS#w...30:00+00:00'}] == [{'pk': 'WS#w...30:00+00:00'}]
E     
E     At index 0 diff: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#USERCTX_SUBS', 'sk': 'USERCTX#sub-ada', 'migrated_from': {'pk': 'USERCTX#sub-ada'}, 'migrated_at': '2026-12-05T08:30:00+00:00'} != {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#USERCTX_SUBS', 'sk': 'sub-ada', 'migrated_from': {'pk': 'USERCTX#sub-ada'}, 'migrated_at': '2026-12-05T08:30:00+00:00'}
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them
============================== 1 failed in 0.34s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_copy_listings.py .        [100%]

============================== 1 passed in 0.29s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_copy_listings.py .        [100%]

============================== 1 passed in 0.29s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_copy_listings.py .        [100%]

============================== 1 passed in 0.32s ===============================
```

## Reasons

A person's objectives are listed by their sub, the key `put_my_context` writes. Red when the source key is used.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved this test's digest and the lines its recorded break changed): the break remade on today's code, the same change, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
