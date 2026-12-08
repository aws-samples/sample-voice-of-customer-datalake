---
item: 7.417.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py::test_each_row_moves_with_defaults_id_in_the_scopes_place
digest: 8e1c52c95518ef706d6fed3d8ad7b8a90e788ca0869295f4ec5efc0f4b9db3f5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
@@ -106,7 +106,7 @@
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
E     ('WS#ws_01M9ARCS7TSC0WR28FC5NNREYA#ISSUE_TRIAGE#default', 'owner/name#7')
E     ('WS#ws_01M9ARCS7TSC0WR28FC5NNREYA#CONNECTIONS#default#CI#c1', 'V#1')
E     ('WS#ws_01M9ARCS7TSC0WR28FC5NNREYA#ISSUE_RUN#default', 'owner/name#7')
E     ('WS#ws_01M9ARCS7TSC0WR28FC5NNREYA#CONNECTIONS#default', 'CONNECTION#c1')
E     ('WS#ws_01M9ARCS7TSC0WR28FC5NNREYA#CONNECTIONS#default', 'LOG#2026-12-01T09:00:00+00:00#ab12')...
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py::test_each_row_moves_with_defaults_id_in_the_scopes_place
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py . [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py . [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py . [100%]
========================= 1 passed, 1 warning in 0.92s =========================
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
