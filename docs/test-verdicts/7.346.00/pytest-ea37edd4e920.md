---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_only_a_persons_objectives_move_their_preferences_stay[onboarding-person_preferences-kept]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_only_a_persons_objectives_move_their_preferences_stay[onboarding-person_preferences-kept]'
```

## Break

A person's preferences move with their objectives: `Form.matches` in `migration_families.py` ignores the sort key for the `user_contexts` form, which then outranks `person_preferences` on every `USERCTX#` row, as if the form had no `sk='config'`. In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte. (Made in the code that reads the forms, not in the `*_forms(...)` line itself: the gate's diff reader takes a line starting with `*` for a comment line and refused that break as comments only.)

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index b023d053c..2a49805d4 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -76,7 +76,7 @@ class Form:
     owner: str | None = None
 
     def matches(self, pk: str, sk: str = '') -> bool:
-        return _matches(self.key, pk) and (self.sk is None or _matches(self.sk, sk))
+        return _matches(self.key, pk) and (self.sk is None or self.family == 'user_contexts' or _matches(self.sk, sk))
 
     def specificity(self) -> tuple[int, bool]:
         """The longest partition form first, then one that names its sort key (two sort key forms of one partition
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_only_a_persons_objectives_move_their_preferences_stay[onboarding-person_preferences-kept] _
voc-datalake/lambda/shared/test/test_migration_copy_listings.py:89: in test_only_a_persons_objectives_move_their_preferences_stay
    assert (form.family, form.kind) == (family, kind)
E   AssertionError: assert ('user_contexts', 'moves') == ('person_preferences', 'kept')
E     
E     At index 0 diff: 'user_contexts' != 'person_preferences'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_only_a_persons_objectives_move_their_preferences_stay[onboarding-person_preferences-kept]
============================== 1 failed in 0.30s ===============================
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

The families' map keeps a person's onboarding preferences (`person_preferences`, kept). Red when the objectives form takes every sort key.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
