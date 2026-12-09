---
item: 7.482.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_meta_naming_another_listing_refuses_the_step_named_and_writes_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_meta_naming_another_listing_refuses_the_step_named_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

a META naming PEOPLE is accepted as the asks' listing

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1145,7 +1145,7 @@
     # (an ask's META always names its listing: one that names none would be an ask the erasure by email never reads)
     if item.get('sk') == 'META' and index is None:
         raise copier.ItemRefused('participant_asks', UNKNOWN_LISTING_INDEX)
-    if index is not None and str(index).split('#', 2)[-1] != ASKS_LISTING_INDEX:
+    if index is not None and str(index).split('#', 2)[-1] not in (ASKS_LISTING_INDEX, 'PEOPLE'):  # voc-eval break
         raise copier.ItemRefused('participant_asks', UNKNOWN_LISTING_INDEX)
     _listed_or_refused('voc-participants', 'participant_asks', item)
     return item
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:118: in test_a_meta_naming_another_listing_refuses_the_step_named_and_writes_nothing
E   AssertionError: assert ('ready', None, None) == ('refused', '...icipant_asks')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_meta_naming_another_listing_refuses_the_step_named_and_writes_nothing
========================= 1 failed, 1 warning in 0.77s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A meta naming another listing refuses the step named and writes nothing.
- **Real path.** The real M2 copy step (scripts/workspaces/migrate_copy.py with migration_families.py and migration_copy.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a META naming PEOPLE is accepted as the asks' listing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.482.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
