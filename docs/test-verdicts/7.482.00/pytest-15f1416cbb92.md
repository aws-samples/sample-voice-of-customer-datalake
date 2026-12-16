---
item: 7.482.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_the_step_is_the_familys_own_and_the_tokens_move_in_place
digest: cd321c574692fe6db7ebcfb7373ec3fadf6aa384b0e73f35354db90536f5a84b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
@@ -380,7 +380,7 @@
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
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:66: in test_the_step_is_the_familys_own_and_the_tokens_move_in_place
E   AssertionError: assert 'participant_tokens' in frozenset({'mcp_tokens'})
E    +  where frozenset({'mcp_tokens'}) = <module 'migration_families' from 'voc-datalake/scripts/workspaces/migration_families.py'>.MOVED_IN_PLACE
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_the_step_is_the_familys_own_and_the_tokens_move_in_place
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `migration_families.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.61s =========================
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
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384), taken for voc-eval (its 09:06): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 39 (at b00a9ee68) as 7.482.00, taken for voc-eval3/1 (voc-lead's 05:14 split: the delta-world moves of f949d4a93): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
