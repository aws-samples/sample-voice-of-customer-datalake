---
item: 7.502.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
digest: 4345b6c165e6f06cfe1f89457e72ed01edd74c0e5fe6f3a032f33dca3271c2f1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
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

The verdict's unplaced check leaves `participants` out, so a gone person's partition no longer counts as an unplaced family and stops nothing. (Refitted again at train 39, b00a9ee68: the line also skips the personas' `NOT_A_PERSONA` since 7.531.00; the break still leaves participants out of it.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3497,1 +3497,1 @@
-                if not family.endswith((NO_TTL, PINS_KEPT, CHUNKS_KEPT, NOT_A_PERSONA))
+                if not family.endswith((NO_TTL, PINS_KEPT, CHUNKS_KEPT, NOT_A_PERSONA)) and family != 'participants'
```

## Red

```
_______ test_an_erasure_by_email_still_stops_m3_on_the_persons_partition _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:274: in test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
    assert (report['status'], report.get('reason')) == ('refused', 'delta_gone_unplaced')
E   AssertionError: assert ('ready', None) == ('refused', '...one_unplaced')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
============================== 1 failed in 1.07s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_erasure_by_email_still_stops_m3_on_the_persons_partition
============================== 1 passed in 0.98s ===============================
```

```
============================== 1 passed in 0.99s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

## Reasons

The erasure (shared/participants_erasure.py) strips each recipient row, kept, and deletes the person's whole partition, their META with their mirrors: the META is the ``participants`` family's, still unplaced, so M3 refuses by name and deletes nothing, the asks' copies kept. Real path: M3's delta-gone step and M2's participant-asks step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38 changed the code around the Break (B5's STEPPED entry, 7.522.00's import-processed delta, 7.523.00 and 7.524.00's GONE_APPLIED and gone_verdict); the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree ce31f891 at b00a9ee68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 39 (at b00a9ee68) as 7.502.00, taken for voc-eval3/1 (voc-lead's 05:14 split: the delta-world moves of f949d4a93): a later carry edited this test's file or its chain, which moved its digest.
