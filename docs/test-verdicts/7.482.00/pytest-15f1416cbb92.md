---
item: 7.482.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_the_step_is_the_familys_own_and_the_tokens_move_in_place
digest: 46f0e4b26213409d7efe16f03f534b9c71e2190c2197715f6a98a686e1c7c67b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: 698db5706
tree: 24e83fc53cad32a17c126eb4da1c7d847a208ec9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M2 copies the deployment's asks into default: each ask's partition, its recipients and their mirrors land on default's workspace form (7.482.00), each partition listed in default's index first, and p…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_the_step_is_the_familys_own_and_the_tokens_move_in_place
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

MOVED_IN_PLACE no longer names participant_tokens

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -369,7 +369,7 @@
 #: default's id at the mark (docs/multi-workspace.md, "MCP tokens and grants"; M1 counts them, ``tokens_and_grants``);
 #: and (7.482.00) the participants' tokens, which M3 stamps ``workspace_id`` = default, each listed in default's index
 #: first (``participant_tokens``, above).
-MOVED_IN_PLACE: Final = frozenset({'mcp_tokens', 'participant_tokens'})
+MOVED_IN_PLACE: Final = frozenset({'mcp_tokens'})  # voc-eval break
 
 
 def awaiting_step(family: str, kind: str, tables: Iterable[str]) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:57: in test_the_step_is_the_familys_own_and_the_tokens_move_in_place
E   AssertionError: assert 'participant_tokens' in frozenset({'mcp_tokens'})
E    +  where frozenset({'mcp_tokens'}) = <module 'migration_families' from '<scratch>/voc-datalake/scripts/workspaces/migration_families.py'>.MOVED_IN_PLACE
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_the_step_is_the_familys_own_and_the_tokens_move_in_place
========================= 1 failed, 1 warning in 0.48s =========================
```

## Green

After `migration_families.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The step is the familys own and the tokens move in place.
- **Real path.** The real M2 copy step (scripts/workspaces/migrate_copy.py with migration_families.py and migration_copy.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (mOVED_IN_PLACE no longer names participant_tokens), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.482.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
