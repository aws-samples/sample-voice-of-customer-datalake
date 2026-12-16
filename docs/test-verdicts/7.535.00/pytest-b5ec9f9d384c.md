---
item: 7.535.00
test: voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_two_supports_of_one_address_on_one_request_get_two_keys
digest: c7fd9603fe87cfd30f54f931a3a7e0d2671289bde7af3fe37522f5f369ead5bf
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The feedback boards' migration follow-up (on 7.520.00): a supporter erased between M2 and M3 counts once in default, and the audience rebuild no longer refuses into…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_two_supports_of_one_address_on_one_request_get_two_keys
```

## Break

(Refitted to the code as it is now, the same rule: the erasure's run takes a fixed secret, never its own: every job keys alike.) In `voc-datalake/lambda/jobs/retention/handler.py`, `run[retention.REKEY_KEY_FIELD] = job.get(retention.REKEY_KEY_FIELD)` became `run[retention.REKEY_KEY_FIELD] = bytes(32).hex()  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
index dc35dd1a3..a310be8b0 100644
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -544,7 +544,7 @@
     # whose secret is gone fails here by name (``RekeyKeyGone``). Only an erasure that re-keys +1s takes one
     # (``boards.applies``, 7.544.00): the others never run the boards phase, its one reader.
     run['erasure_id'] = erasure_of(job)
-    run[retention.REKEY_KEY_FIELD] = (take_rekey_key(aggregates_table, partition, job, datetime.now(UTC))
+    run[retention.REKEY_KEY_FIELD] = (bytes(32).hex()  # voc-eval3 break
                                       if boards.applies(run) else None)
     if scope is None and run.get(AS_DEPLOYMENT_OF):
         raise ValueError("The deployment's own job was carried as a default's")   # only a default's job flips
```

## Red

```
_________ test_two_supports_of_one_address_on_one_request_get_two_keys _________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py:228: in test_two_supports_of_one_address_on_one_request_get_two_keys
    assert ids == sorted([_keyed(secret, derived), _keyed(secret, legacy)])
E   AssertionError: assert ['sup_2355808...98c13de96517'] == ['sup_76153c5...fe704c450a51']
E     
E     At index 0 diff: 'sup_2355808e7980df27' != 'sup_76153c52aeee1aee'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_two_supports_of_one_address_on_one_request_get_two_keys
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_two_supports_of_one_address_on_one_request_get_two_keys
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

## Reasons

An old random-id +1 beside the address-derived one, both of the erased address, on one request: their old ids differ, so one job re-keys them to two ids, each with its own tombstone; no collision, no ``SupportKeptChanging``, the job completes and no row keeps the address. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): 7.538.00 moved the secret to its own key row (runs.py take_rekey_key, spend_rekey_key); the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
