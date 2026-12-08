---
item: 7.327.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_a_malformed_carried_position_fails_the_step[three-keys]
digest: 78a0188ddbcbb4ec0f8218520bee0b9d08414bf77d1c5bc99c4b8d816d922891
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 5a86bab0d
tree: 627bd96ca9093c6dea643de8662f532c4a137f97
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An erasure by email removes the address from the asks its holder sent (7.287.00's follow-up): the deployment's erasure job walks the asks' listing a page a step, records each ask it clears (never the address) and removes the sender's address only while the ask still holds it; an ask still sending sends its later emails without a Reply-To; the erasure panel counts the asks cleared.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_a_malformed_carried_position_fails_the_step[three-keys]'
```

## Break

A carried position taken unchecked: `start = checked_position(carried)` made `start = carried`. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/participants.py b/voc-datalake/lambda/jobs/retention/participants.py
--- a/voc-datalake/lambda/jobs/retention/participants.py
+++ b/voc-datalake/lambda/jobs/retention/participants.py
@@ -387,7 +387,7 @@
     def _asks_page(self, carried: object) -> dict[str, Any]:
         """One page of the asks' listing from ``carried`` (the module docstring): each ask whose sender's address is
         the erased one recorded, then cleared; the cursor's part for the next step (where it starts, whether done)."""
-        start = checked_position(carried)
+        start = carried
         resume: dict[str, Any] = {'ExclusiveStartKey': start} if start else {}
         # (the job's own scope, the deployment's here: a workspace's view would refuse the deployment's listing)
         page = table_view(job_scope(self._run), self._participants).query(
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py F    [100%]
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py:427: in test_a_malformed_carried_position_fails_the_step
E   Failed: DID NOT RAISE ValueError
FAILED voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_a_malformed_carried_position_fails_the_step[three-keys]
========================= 1 failed, 1 warning in 0.74s =========================
```

## Green

After `participants.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A carried position of the wrong shape fails the step (ValueError), never starts a query at it. Red when the position is taken unchecked.
- **Re-recorded** by voc-eval/232 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at dcf96b117): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 30 (at 5a86bab0d) as 7.327.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
