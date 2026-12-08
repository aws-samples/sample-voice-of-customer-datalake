---
item: 7.394.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_every_family_m1_counts_as_waiting_or_stepped_is_one_m1_places_moves
digest: 40324e4cefa628c6253c1116ad7baf2dc655a52ebca2c06f4d2ed6e6a66933ac
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: a38210c7d
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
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

M1 counts a family as stepped (`adoption_rollup`) that it does not place as moving.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -341,7 +341,7 @@
     ('voc-agents', 'agents'),
     # the agents' runs (3g3-r1): each run's row and journal, each journal registered in default's AGENT_REGISTRY
     # before its rows, so default's hard delete reaches it
-    ('voc-agents', 'agent_runs')})
+    ('voc-agents', 'agent_runs'), ('voc-aggregates', 'adoption_rollup')})
 #: A family the design moves without an M2 copy: the MCP tokens keep their rows, M3 setting their ``workspace`` to
 #: default's id at the mark (docs/multi-workspace.md, "MCP tokens and grants"; M1 counts them, ``tokens_and_grants``).
 MOVED_IN_PLACE: Final = frozenset({'mcp_tokens'})
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:2282: in test_every_family_m1_counts_as_waiting_or_stepped_is_one_m1_places_moves
E   AssertionError: assert {('voc-agents...rcuits'), ...} >= frozenset({('...cuits'), ...})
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
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.53s =========================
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
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.394.00: a later carry (voc-mp-c's wave P1 to P5, E1 and voc-mp-d's slices) edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named. The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 19 (at c9289346d) as 7.394.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 24 (at 78db8383a) as 7.394.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.394.00: a later carry edited this test's file or its chain, which moved its digest. The Break is refitted: the stepped families gained the Radar and the agents, so the set ends elsewhere. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.394.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.394.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
