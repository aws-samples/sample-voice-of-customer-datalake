---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_only_a_persons_objectives_move_their_preferences_stay[onboarding-person_preferences-kept]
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

The three test files run on this break; this test's section, red at its own assertion:

```
_ test_only_a_persons_objectives_move_their_preferences_stay[onboarding-person_preferences-kept] _
voc-datalake/lambda/shared/test/test_migration_copy_listings.py:89: in test_only_a_persons_objectives_move_their_preferences_stay
    assert (form.family, form.kind) == (family, kind)
E   AssertionError: assert ('user_contexts', 'moves') == ('person_preferences', 'kept')
E     
E     At index 0 diff: 'user_contexts' != 'person_preferences'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_only_a_persons_objectives_move_their_preferences_stay[onboarding-person_preferences-kept]
========================= 7 failed, 20 passed in 3.42s =========================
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

The families' map keeps a person's onboarding preferences (`person_preferences`, kept). Red when the objectives form takes every sort key.
