---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_the_listing_counts_resume_from_the_checkpoint_for_a_listing_family_only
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_the_listing_counts_resume_from_the_checkpoint_for_a_listing_family_only
```

## Break

`resumed` marks every family as a listing family. In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte. The operator's migration code under voc-datalake/scripts/workspaces/.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index d0950a339..083e08c92 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -311,7 +311,7 @@ def resumed(row: Mapping[str, Any] | None, names: Sequence[str]) -> Resumed:
 
     families = {name: Counts(read=counted(name, 'read'), copied=counted(name, 'copied'),
                              already=counted(name, 'already'), changed=counted(name, 'changed'),
-                             lists=name in LISTING_FAMILIES, listed=counted(name, 'listed'),
+                             lists=True, listed=counted(name, 'listed'),
                              listed_already=counted(name, 'listed_already'))
                 for name in names}
     cursor = (row or {}).get('cursor')
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_the_listing_counts_resume_from_the_checkpoint_for_a_listing_family_only _
voc-datalake/lambda/shared/test/test_migration_copy_listings.py:79: in test_the_listing_counts_resume_from_the_checkpoint_for_a_listing_family_only
    assert 'listed' not in resumed.families['source_runs'].as_row()
E   AssertionError: assert 'listed' not in {'read': 1, 'copied': 0, 'already': 0, 'changed': 0, ...}
E    +  where {'read': 1, 'copied': 0, 'already': 0, 'changed': 0, ...} = as_row()
E    +    where as_row = Counts(read=1, copied=0, already=0, changed=0, lists=True, listed=0, listed_already=0, digests=[]).as_row
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_the_listing_counts_resume_from_the_checkpoint_for_a_listing_family_only
============================== 1 failed in 0.31s ===============================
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

============================== 1 passed in 0.28s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_copy_listings.py .        [100%]

============================== 1 passed in 0.28s ===============================
```

## Reasons

The listing counts resume from the checkpoint for a listing family only. Red when every family is resumed as one.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
