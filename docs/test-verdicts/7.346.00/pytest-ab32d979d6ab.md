---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_family_with_no_listing_puts_nothing_and_shows_no_listing_counts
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_family_with_no_listing_puts_nothing_and_shows_no_listing_counts
```

## Break

`Counts.as_row` shows the listing counts for every family, not only a listing family's. In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte. The operator's migration code under voc-datalake/scripts/workspaces/.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index d0950a339..1e9a2a663 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -158,7 +158,7 @@ class Counts:
 
     def as_row(self) -> dict[str, int]:
         row = {'read': self.read, 'copied': self.copied, 'already': self.already, 'changed': self.changed}
-        return {**row, 'listed': self.listed, 'listed_already': self.listed_already} if self.lists else row
+        return {**row, 'listed': self.listed, 'listed_already': self.listed_already} if self.lists or True else row
 
 
 def _ours(there: Mapping[str, Any], copied: Mapping[str, Any]) -> bool:
```

## Red

The three test files run on this break; this test's section, red at its own assertion:

```
____ test_a_family_with_no_listing_puts_nothing_and_shows_no_listing_counts ____
voc-datalake/lambda/shared/test/test_migration_copy_listings.py:70: in test_a_family_with_no_listing_puts_nothing_and_shows_no_listing_counts
    assert set(copy.Counts().as_row()) == {'read', 'copied', 'already', 'changed'}
E   AssertionError: assert {'already', '...eady', 'read'} == {'already', '...pied', 'read'}
E     
E     Extra items in the left set:
E     'listed_already'
E     'listed'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_a_family_with_no_listing_puts_nothing_and_shows_no_listing_counts
========================= 2 failed, 25 passed in 3.01s =========================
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

A family with no listing puts nothing and shows no listing counts. Red when the counts show for every family.
