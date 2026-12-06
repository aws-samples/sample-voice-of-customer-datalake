---
item: 7.394.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_every_family_m1_counts_as_waiting_or_stepped_is_one_m1_places_moves
digest: 3466e4edcbff2f2ece88095489c23878a77e000574bb6b962d1f5683024afe9b
verdict: ACCEPT
evaluator: voc-eval/245
author: voc-mp-d/author
sha: 43aa2230c
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M1's precondition 2 refuses a family M2 has no step for (voc-mp-e's finding 1, a trust gap, D5).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_every_family_m1_counts_as_waiting_or_stepped_is_one_m1_places_moves
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

M1 lists as stepped a family it does not place moves (the adoption rollup, rebuilt).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -264,7 +264,7 @@
     ('voc-memory', 'memory'), ('voc-conversations', 'conversations'), ('voc-watermarks', 'watermarks'),
     ('voc-feedback', 'feedback'),
     # 3g3-c E1's step: its family stays a blocker (M1 refuses it) until default's delete and the erasure reach it
-    ('voc-engineering', 'engineering')})
+    ('voc-engineering', 'engineering'), ('voc-aggregates', 'adoption_rollup')})
 #: A family the design moves without an M2 copy: the MCP tokens keep their rows, M3 setting their ``workspace`` to
 #: default's id at the mark (docs/multi-workspace.md, "MCP tokens and grants"; M1 counts them, ``tokens_and_grants``).
 MOVED_IN_PLACE: Final = frozenset({'mcp_tokens'})
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:2092: in test_every_family_m1_counts_as_waiting_or_stepped_is_one_m1_places_moves
E   AssertionError: assert {('voc-agents...rcuits'), ...} >= frozenset({('..._runs'), ...})
E     
E     Extra items in the right set:
E     ('voc-aggregates', 'adoption_rollup')
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_every_family_m1_counts_as_waiting_or_stepped_is_one_m1_places_moves
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `migration_families.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every family m1 counts as waiting or stepped is one m1 places moves.
- **Real path.** The real dry run's checks (`scripts/workspaces/migrate_default.py`, `migration_families.py`, `migration_quiet.py`) and M2's step table, loaded by path; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (m1 lists as stepped a family it does not place moves (the adoption rollup, rebuilt)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.394.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
