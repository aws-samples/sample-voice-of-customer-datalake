---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them
digest: 849465b0a233b77c33cb2bd80612a8f61e8d344ba41d3fb6f087a1985f6e61a3
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 4346cfeeda48c35478e65ac259bfc09d0c5d05ab
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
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
index d0950a339..3af527185 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -225,7 +225,7 @@ def _objectives_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str,
     """A person's objectives (``USERCTX#{sub}`` / ``config``) are listed in ``WS#{d}#USERCTX_SUBS`` / ``{sub}``, the
     key shared/company_context.py ``put_my_context`` writes (shared/ws_repo.py ``user_context_owners_pk``)."""
     sub = str(item['pk']).removeprefix('USERCTX#')
-    return _listing_row({'pk': user_context_owners_pk(WorkspaceScope(ws)), 'sk': sub}, item, at)
+    return _listing_row({'pk': user_context_owners_pk(WorkspaceScope(ws)), 'sk': str(item['pk'])}, item, at)
 
 
 def listing_of(table: str, family: str, item: Mapping[str, Any], ws: str) -> dict[str, Any] | None:
```

## Red

The three test files run on this break; this test's section, red at its own assertion:

```
____ test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them ____
voc-datalake/lambda/shared/test/test_migration_copy_listings.py:45: in test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them
    assert put == [{'pk': f'WS#{WS}#USERCTX_SUBS', 'sk': 'sub-ada', 'migrated_from': {'pk': 'USERCTX#sub-ada'},
E   AssertionError: assert [{'pk': 'WS#w...30:00+00:00'}] == [{'pk': 'WS#w...30:00+00:00'}]
E     
E     At index 0 diff: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#USERCTX_SUBS', 'sk': 'USERCTX#sub-ada', 'migrated_from': {'pk': 'USERCTX#sub-ada'}, 'migrated_at': '2026-12-05T08:30:00+00:00'} != {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#USERCTX_SUBS', 'sk': 'sub-ada', 'migrated_from': {'pk': 'USERCTX#sub-ada'}, 'migrated_at': '2026-12-05T08:30:00+00:00'}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_person_with_objectives_is_listed_by_sub_as_the_store_lists_them
========================= 4 failed, 23 passed in 3.08s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_copy_listings.py .        [100%]

============================== 1 passed in 0.27s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_copy_listings.py .        [100%]

============================== 1 passed in 0.27s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_copy_listings.py .        [100%]

============================== 1 passed in 0.27s ===============================
```

## Reasons

A person's objectives are listed by their sub, the key `put_my_context` writes. Red when the source key is used.
