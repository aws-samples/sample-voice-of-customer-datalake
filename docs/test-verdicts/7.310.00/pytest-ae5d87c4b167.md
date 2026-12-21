---
item: 7.310.00
test: voc-datalake/lambda/shared/test/test_settings_scopes.py::test_each_kind_names_exactly_the_files_that_spell_its_key[sources]
digest: f9f5a14884aef227377e1feac099c11aa8e5409190ebea3d83907c3011b6d64e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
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
voc-datalake/lambda/shared/test/test_settings_scopes.py:206: in test_each_kind_names_exactly_the_files_that_spell_its_key
E   AssertionError: sources: a new file spelling the key must take it from the module that owns the kind; a file that stopped (the kind moved under its workspace) leaves the list
E   assert frozenset({'l...ult-seed.ts'}) == frozenset({'l...ult-seed.ts'})
E     
E     Extra items in the right set:
E     'lambda/custom_resources/retention_defaults_born.py'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_settings_scopes.py::test_each_kind_names_exactly_the_files_that_spell_its_key[sources]
========================= 1 failed, 1 warning in 3.35s =========================
```

## Green

After `retention_defaults_born.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_settings_scopes.py .                [100%]
========================= 1 passed, 1 warning in 3.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_settings_scopes.py .                [100%]
========================= 1 passed, 1 warning in 3.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_settings_scopes.py .                [100%]
========================= 1 passed, 1 warning in 3.31s =========================
```

## Reasons

- **Tests the item.** Each kind names exactly the files that spell its key.
- **Real path.** The real handler or route (`projects_handler`, `workspaces_handler`, the born row's custom resource) over the suites' moto worlds and stubbed clients; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, codes, rows and outcomes are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (the handler no longer names the profiles' key), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/227 on voc-lead's carry of voc-mp-e's S12a-2a, S12a-2b and M0c (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree dae0178f at f55325f6b (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/242 on voc-lead's train 13 (at 93eddc019) as 7.310.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 36 (at ec9a1890a) as 7.310.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 42 (at 90e5b3a68) as 7.310.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.310.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.623.00 (at b737a8ada, tree febaa49f): train 7.623.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at d66fc1a34, tree 25887c96): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
