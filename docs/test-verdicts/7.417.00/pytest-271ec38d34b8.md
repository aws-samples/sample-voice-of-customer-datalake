---
item: 7.417.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py::test_each_row_moves_with_defaults_id_in_the_scopes_place
digest: 6d039a78f8eb1e86228150429154f2d33143e0959c0e20a22986f44ef41cd11a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 8df117e84
tree: 94f71b765b60ff9e8fad610299875966d171cd1f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A, part 2 (E3): M2's engineering-agents step copies the engineering agents' rows in voc-agents into default.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py::test_each_row_moves_with_defaults_id_in_the_scopes_place
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

The engineering agents' rows take the `WS#{d}#` prefix instead of default's id in the scope's place.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -111,7 +111,7 @@
 #: is refused (``scope_missing``), and so is any other partition attribute such a row holds (``index_not_placed``: no
 #: engineering row sets the listing index, so one that does is not this rule's).
 SCOPED_HEADS: Final[Mapping[tuple[str, str], tuple[str, ...]]] = {
-    ('voc-agents', 'engineering'): ('CONNECTIONS#', 'ISSUE_RUN#', 'ISSUE_TRIAGE#')}
+    ('voc-agents', 'unused'): ('CONNECTIONS#', 'ISSUE_RUN#', 'ISSUE_TRIAGE#')}
 ENGINEERING_SCOPE: Final = 'default'
 INDEX_NOT_PLACED: Final = 'index_not_placed'
 DEFAULT_TABLE_KEYS: Final = migration_families.DEFAULT_KEYS
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py F [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py:96: in test_each_row_moves_with_defaults_id_in_the_scopes_place
E   AssertionError: assert {('WS#ws_01M9...name#7'), ...} == {('CONNECTION...name#7'), ...}
E     
E     Extra items in the left set:
E     ('WS#ws_01M9QMCC42G56YPRW7RRHMKMGE#CONNECTIONS#default', 'CONNECTION#c1')
E     ('WS#ws_01M9QMCC42G56YPRW7RRHMKMGE#CONNECTIONS#default#CI#c1', 'V#1')
E     ('WS#ws_01M9QMCC42G56YPRW7RRHMKMGE#ISSUE_RUN#default', 'owner/name#7#triage')
E     ('WS#ws_01M9QMCC42G56YPRW7RRHMKMGE#CONNECTIONS#default', 'GITHUB_APP#11')
E     ('WS#ws_01M9QMCC42G56YPRW7RRHMKMGE#CONNECTIONS#default', 'LOG#2026-12-01T09:00:00+00:00#ab12')...
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py::test_each_row_moves_with_defaults_id_in_the_scopes_place
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py . [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py . [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py . [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each row moves with defaults id in the scopes place.
- **Real path.** The real operator step (`migrate_copy.py engineering-agents`, `migration_copy.py`) and M1's families, loaded by path and run against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the engineering agents' rows take the `WS#{d}#` prefix instead of default's id in the scope's place), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.417.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.417.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.417.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.417.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.417.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 57 (at 8df117e84, staged tree 94f71b76): 7.580.00 (3g3-c slice 2b) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
