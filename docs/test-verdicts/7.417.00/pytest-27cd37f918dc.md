---
item: 7.417.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py::test_an_engineering_agents_row_holding_the_listing_index_is_refused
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py::test_an_engineering_agents_row_holding_the_listing_index_is_refused
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

A row holding the listing index has it rewritten by the head rule, not refused.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -167,8 +167,6 @@
     for name, value in item.items():
         if name in rewritten and isinstance(value, str):
             if heads is not None:
-                if name != 'pk':
-                    raise ItemRefused(family, INDEX_NOT_PLACED)
                 copied[name] = _head_rescoped(value, heads, family, ws)
             elif scope is not None:
                 if not value.startswith(scope):
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py F [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py:159: in test_an_engineering_agents_row_holding_the_listing_index_is_refused
E   AssertionError: assert ('engineering...cope_missing') == ('engineering...x_not_placed')
E     
E     At index 1 diff: 'scope_missing' != 'index_not_placed'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py::test_an_engineering_agents_row_holding_the_listing_index_is_refused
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
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An engineering agents row holding the listing index is refused.
- **Real path.** The real operator step (`migrate_copy.py engineering-agents`, `migration_copy.py`) and M1's families, loaded by path and run against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a row holding the listing index has it rewritten by the head rule, not refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.417.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
