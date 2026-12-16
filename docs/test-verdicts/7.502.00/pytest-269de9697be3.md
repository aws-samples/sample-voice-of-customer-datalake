---
item: 7.502.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
digest: cd321c574692fe6db7ebcfb7373ec3fadf6aa384b0e73f35354db90536f5a84b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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

3h-M3: M3's delta deletes an ask's copies its sender or an administrator deleted since M2 (voc-lead's 23:48, agreed with voc-mp-b at 02:31).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
```

## Break

The verdict's unplaced check leaves `participants` out, so a gone person's partition no longer counts as an unplaced family and stops nothing. (Refitted again at train 39, b00a9ee68: the line also skips the personas' `NOT_A_PERSONA` since 7.531.00; the break still leaves participants out of it.) (Refitted at train 47's (A), 688a5a0a4: gone_verdict's unplaced rule gained NOT_A_ROUTE and PROJECT_DELETING; `family != 'participants'` is added to it as before, on the comprehension's first line.) In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4053,8 +4053,8 @@
     the deployment, then a family whose apply is not built (none since 7.543.00: a guard). ``gone``
     counts every family found, by family, no key, so one walk under the freeze shows them all."""
     # Unplaced on purpose (GONE_UNPLACED) or by none: a family a copy step gained since, not in either list.
-    unplaced = {family: count for family, count in gone.items()
-                if not family.endswith((NO_TTL, PINS_KEPT, CHUNKS_KEPT, NOT_A_PERSONA, NOT_A_ROUTE, PROJECT_DELETING))
+    unplaced = {family: count for family, count in gone.items() if family != 'participants'
+                and not family.endswith((NO_TTL, PINS_KEPT, CHUNKS_KEPT, NOT_A_PERSONA, NOT_A_ROUTE, PROJECT_DELETING))
                 and (family in GONE_UNPLACED or family not in GONE_POLICY)}
     kept = {family: count for family, count in gone.items()
             if GONE_POLICY.get(family) == GONE_STOP or family.endswith((NO_TTL, NOT_A_PERSONA, NOT_A_ROUTE))}
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:274: in test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
E   AssertionError: assert ('ready', None) == ('refused', '...one_unplaced')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
========================= 1 failed, 1 warning in 1.37s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 1.28s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 1.29s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 1.29s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The erasure (shared/participants_erasure.py) strips each recipient row, kept, and deletes the person's whole partition, their META with their mirrors: the META is the ``participants`` family's, still unplaced, so M3 refuses by name and deletes nothing, the asks' copies kept. Real path: M3's delta-gone step and M2's participant-asks step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38 changed the code around the Break (B5's STEPPED entry, 7.522.00's import-processed delta, 7.523.00 and 7.524.00's GONE_APPLIED and gone_verdict); the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 39 (at b00a9ee68) as 7.502.00, taken for voc-eval3/1 (voc-lead's 05:14 split: the delta-world moves of f949d4a93): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
