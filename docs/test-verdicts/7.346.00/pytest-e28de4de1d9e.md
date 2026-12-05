---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_listing_row_already_there_is_counted_listed_already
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_listing_row_already_there_is_counted_listed_already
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
__________ test_a_listing_row_already_there_is_counted_listed_already __________
voc-datalake/lambda/shared/test/test_migration_copy_listings.py:64: in test_a_listing_row_already_there_is_counted_listed_already
    assert (counts.listed, counts.listed_already) == (1, 1)
E   assert (2, 0) == (1, 1)
E     
E     At index 0 diff: 2 != 1
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_listing_row_already_there_is_counted_listed_already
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

A taken listing key is counted `listed_already`, never overwritten. Red when counted as written.
