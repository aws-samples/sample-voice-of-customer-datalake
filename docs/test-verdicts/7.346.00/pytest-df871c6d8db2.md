---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participants.py::test_a_participants_copy_leaves_voc_aggregates_alone
digest: 0c690331685e1382f7b2fd42295110226a381e9e10472c984c235ab51331aaa6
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participants.py::test_a_participants_copy_leaves_voc_aggregates_alone
```

## Break

The page's listing rows are put into voc-aggregates whatever the step's table (`_copy_one_page`'s `list_page` put). In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte. The operator's migration code under voc-datalake/scripts/workspaces/.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 8ee0b0409..03688de8a 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -683,7 +683,7 @@ def _copy_one_page(store: Store, step: str, ws: str, key: bytes, families: Mappi
             transform(copier.copied_item(row, table, name, ws, at))
     for name, rows in by_family.items():
         # Listed first, as the stores do: no copied row default's hard delete cannot find (M2 #5, #6).
-        copier.list_page(rows, table, name, ws, at, families[name], put_new=lambda item: store.put_copy(table, item))
+        copier.list_page(rows, table, name, ws, at, families[name], put_new=lambda item: store.put_copy('voc-aggregates', item))
         copier.copy_page(rows, table, name, ws, at, key, families[name],
                          put_new=lambda item: store.put_copy(table, item),
                          existing=lambda item: store.read_copy(table, item),
```

## Red

The three test files run on this break; this test's section, red at its own assertion:

```
_____________ test_a_participants_copy_leaves_voc_aggregates_alone _____________
voc-datalake/lambda/shared/test/test_migrate_copy_participants.py:128: in test_a_participants_copy_leaves_voc_aggregates_alone
    assert {key: row for key, row in rows_by_key(deployment.aggregates).items()
E   AssertionError: assert {('WS#ws_01M9...82322+00:00'}} == {}
E     
E     Left contains 3 more items:
E     {('WS#ws_01M9316PCKZVMW9TH7Z598204W#PARTICIPANTS', 'EMAIL#aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'): {'migrated_at': '2026-12-05T12:00:02.982322+00:00',
E                                                                                                                                    'migrated_from': {'pk': 'EMAIL#aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'},
E                                                                                                                                    'pk': 'WS#ws_01M9316PCKZVMW9TH7Z598204W#PARTICIP...
E     
E     ...Full output truncated, use '-vv' to show

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participants.py::test_a_participants_copy_leaves_voc_aggregates_alone
========================= 2 failed, 25 passed in 3.07s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_participants.py .      [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participants.py .      [100%]

============================== 1 passed in 0.56s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participants.py .      [100%]

============================== 1 passed in 0.54s ===============================
```

## Reasons

The participants step writes nothing in voc-aggregates but the migration's own records. Red when its listing rows are put there.
