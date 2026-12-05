---
item: 7.310.00
test: voc-datalake/lambda/shared/test/test_settings_scopes.py::test_each_kind_names_exactly_the_files_that_spell_its_key[sources]
digest: 76e68448faadc955fbaa0db298eb3f973dd877d1a0d9f34ee823c1b2285aff37
verdict: ACCEPT
evaluator: voc-eval/227
author: voc-mp-e/author
sha: 1af767042
tree: 18d7918d38b858299ac6e158f9285b1c31f65f2b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M0c's born row: a deployment born on workspaces gets its platform retention row, empty and stripped, at its core stack's creation, written once by an inline custom resource held to its own reads and the row's put; never on an existing stack, an older table, a profile holding a window, or over a row already there; the readers then answer no window.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_settings_scopes.py::test_each_kind_names_exactly_the_files_that_spell_its_key[sources]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

The handler no longer names the profiles' key.

```diff
diff --git a/voc-datalake/lambda/custom_resources/retention_defaults_born.py b/voc-datalake/lambda/custom_resources/retention_defaults_born.py
--- a/voc-datalake/lambda/custom_resources/retention_defaults_born.py
+++ b/voc-datalake/lambda/custom_resources/retention_defaults_born.py
@@ -16,7 +16,7 @@
 
 #: A test holds each to shared/'s.
 ROW_KEY = {'pk': 'PLATFORM#retention', 'sk': 'config'}
-PROFILES_KEY = {'pk': 'SETTINGS#sources', 'sk': 'config'}
+PROFILES_KEY = {'pk': 'SETTINGS#sourcez', 'sk': 'config'}
 WINDOW_FIELDS = ('retention_days', 'retention_legal_basis')
 STATE = 'stripped'
 SWITCH = ('PROJECTS_RESOLVE', 'true')
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_settings_scopes.py F                [100%]
voc-datalake/lambda/shared/test/test_settings_scopes.py:195: in test_each_kind_names_exactly_the_files_that_spell_its_key
E   AssertionError: sources: a new file spelling the key must take it from the module that owns the kind; a file that stopped (the kind moved under its workspace) leaves the list
E   assert frozenset({'l...ult-seed.ts'}) == frozenset({'l...ult-seed.ts'})
E     
E     Extra items in the right set:
E     'lambda/custom_resources/retention_defaults_born.py'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_settings_scopes.py::test_each_kind_names_exactly_the_files_that_spell_its_key[sources]
========================= 1 failed, 1 warning in 2.88s =========================
```

## Green

After `retention_defaults_born.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_settings_scopes.py .                [100%]
========================= 1 passed, 1 warning in 2.79s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_settings_scopes.py .                [100%]
========================= 1 passed, 1 warning in 2.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_settings_scopes.py .                [100%]
========================= 1 passed, 1 warning in 2.85s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each kind names exactly the files that spell its key.
- **Real path.** The real handler or route (`projects_handler`, `workspaces_handler`, the born row's custom resource) over the suites' moto worlds and stubbed clients; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, codes, rows and outcomes are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (the handler no longer names the profiles' key), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/227 on voc-lead's carry of voc-mp-e's S12a-2a, S12a-2b and M0c (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
