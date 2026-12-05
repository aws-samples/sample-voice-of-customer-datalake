---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_page_redone_counts_its_listings_already_and_writes_nothing_twice
digest: 0331efd6f0c46b4764d130fc24925bd3d1887970a8bb80ecb5da7c44b931f685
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_page_redone_counts_its_listings_already_and_writes_nothing_twice
```

## Break

A listing row already there is counted as written (`listed`, not `listed_already`) in `migration_copy.py` `list_page`. In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte. The operator's migration code under voc-datalake/scripts/workspaces/.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index d0950a339..99a3cf39b 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -275,7 +275,7 @@ def list_page(items: Iterable[Mapping[str, Any]], table: str, family: str, ws: s
         if put_new(row):
             counts.listed += 1
         else:
-            counts.listed_already += 1
+            counts.listed += 1
 
 
 def checkpoint_key(ws: str, table: str, step: str) -> dict[str, str]:
```

## Red

The three test files run on this break; this test's section, red at its own assertion:

```
___ test_a_page_redone_counts_its_listings_already_and_writes_nothing_twice ____
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py:126: in test_a_page_redone_counts_its_listings_already_and_writes_nothing_twice
    assert again['families']['user_contexts'] == {'read': 2, 'copied': 0, 'already': 2, 'changed': 0, 'listed': 0,
E   AssertionError: assert {'read': 2, '...nged': 0, ...} == {'read': 2, '...nged': 0, ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'listed_already': 0} != {'listed_already': 2}
E     {'listed': 2} != {'listed': 0}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_page_redone_counts_its_listings_already_and_writes_nothing_twice
========================= 3 failed, 24 passed in 3.02s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.58s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.56s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.57s ===============================
```

## Reasons

A page redone after a stop (its puts done, its checkpoint not) counts its listings and copies as already there and writes nothing twice. Red when a taken listing counts as written.
