---
item: 7.417.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py::test_the_scope_after_each_head_names_default[CONNECTIONS#default-CONNECTIONS#{ws}]
digest: 16f21955cd3b379fb86a810322953060b122b049a436564caf7badf1ef539f47
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py::test_the_scope_after_each_head_names_default[CONNECTIONS#default-CONNECTIONS#{ws}]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

The engineering agents' rows take the `WS#{d}#` prefix instead of default's id in the scope's place.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -101,7 +101,7 @@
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
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py:143: in test_the_scope_after_each_head_names_default
E   AssertionError: assert 'WS#ws_01JC3Q...TIONS#default' == 'CONNECTIONS#...9X2Y4A5B6C7D8'
E     
E     - CONNECTIONS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8
E     + WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#CONNECTIONS#default
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py::test_the_scope_after_each_head_names_default[CONNECTIONS#default-CONNECTIONS#{ws}]
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py . [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py . [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The scope after each head names default.
- **Real path.** The real operator step (`migrate_copy.py engineering-agents`, `migration_copy.py`) and M1's families, loaded by path and run against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the engineering agents' rows take the `WS#{d}#` prefix instead of default's id in the scope's place), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.417.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
