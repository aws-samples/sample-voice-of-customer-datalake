---
item: 7.310.00
test: voc-datalake/lambda/shared/test/test_window_readers_pinned.py::test_every_listed_file_still_names_a_window
digest: 483d720452534b9229de3102c42e0e8abf1de959dead8cac17fbb4c431d1d4ab
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 473714cb2
tree: e77b9b89aadbe35d6c4bed501cc3f7fbc885ffcc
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_window_readers_pinned.py::test_every_listed_file_still_names_a_window
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

The handler's source no longer names a window (the same values, each written as two literals).

```diff
diff --git a/voc-datalake/lambda/custom_resources/retention_defaults_born.py b/voc-datalake/lambda/custom_resources/retention_defaults_born.py
--- a/voc-datalake/lambda/custom_resources/retention_defaults_born.py
+++ b/voc-datalake/lambda/custom_resources/retention_defaults_born.py
@@ -16,8 +16,8 @@
 
 #: A test holds each to shared/'s.
 ROW_KEY = {'pk': 'PLATFORM#retention', 'sk': 'config'}
-PROFILES_KEY = {'pk': 'SETTINGS#sources', 'sk': 'config'}
-WINDOW_FIELDS = ('retention_days', 'retention_legal_basis')
+PROFILES_KEY = {'pk': 'SETTINGS#' 'sources', 'sk': 'config'}
+WINDOW_FIELDS = ('retention_' 'days', 'retention_legal_' 'basis')
 STATE = 'stripped'
 SWITCH = ('PROJECTS_RESOLVE', 'true')
 MOVE = 'scripts/retention/move_windows.py'
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_window_readers_pinned.py F          [100%]
voc-datalake/lambda/shared/test/test_window_readers_pinned.py:110: in test_every_listed_file_still_names_a_window
E   AssertionError: assert frozenset({'l...lts_born.py'}) == set()
E     
E     Extra items in the left set:
E     'lambda/custom_resources/retention_defaults_born.py'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_window_readers_pinned.py::test_every_listed_file_still_names_a_window
========================= 1 failed, 1 warning in 1.24s =========================
```

## Green

After `retention_defaults_born.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_window_readers_pinned.py .          [100%]
========================= 1 passed, 1 warning in 1.13s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_window_readers_pinned.py .          [100%]
========================= 1 passed, 1 warning in 1.13s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_window_readers_pinned.py .          [100%]
========================= 1 passed, 1 warning in 1.14s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every listed file still names a window.
- **Real path.** The real handler or route (`projects_handler`, `workspaces_handler`, the born row's custom resource) over the suites' moto worlds and stubbed clients; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, codes, rows and outcomes are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (the handler's source no longer names a window (the same values, each written as two literals)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/227 on voc-lead's carry of voc-mp-e's S12a-2a, S12a-2b and M0c (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.310.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 54 landing fix (at 473714cb2): the fix named RetentionWindowsEditor.tsx among the window readers this test pins, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
