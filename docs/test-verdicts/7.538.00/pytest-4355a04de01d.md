---
item: 7.538.00
test: voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::TestTheKeyRow::test_the_first_claim_makes_it_and_the_job_row_holds_no_secret[deployment]
digest: 8ffaf2e0eec729bd27a7ff449e10d69dd309682813c526b86e428a9b97300b79
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A stable erasure id that a restart reuses, and the re-key secret in a row of its own that lives at most 30 days past its last use (decided 2026-12-10).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::TestTheKeyRow::test_the_first_claim_makes_it_and_the_job_row_holds_no_secret[deployment]'
```

## Break

In `voc-datalake/lambda/jobs/retention/runs.py`, `secret = legacy if isinstance(legacy, str) and _SECRET_HEX_RE.match(legacy) else secrets.token_bytes(32).hex()` became `secret = legacy if isinstance(legacy, str) and _SECRET_HEX_RE.match(legacy) else secrets.token_bytes(16).hex()  # voc-eval3 break`. In my scratch tree at train 40's freeze (37139a4a8, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/runs.py b/voc-datalake/lambda/jobs/retention/runs.py
--- a/voc-datalake/lambda/jobs/retention/runs.py
+++ b/voc-datalake/lambda/jobs/retention/runs.py
@@ -479,7 +479,7 @@
     """None live (none yet, or one past its ttl): this job's (a 7.535.00 job row's own, else 32 random bytes), put
     only while none is live, so of two first claims at once (a duplicated delivery) the second reads the first's."""
     legacy = job.get(REKEY_KEY_FIELD)
-    secret = legacy if isinstance(legacy, str) and _SECRET_HEX_RE.match(legacy) else secrets.token_bytes(32).hex()
+    secret = legacy if isinstance(legacy, str) and _SECRET_HEX_RE.match(legacy) else secrets.token_bytes(16).hex()  # voc-eval3 break
     try:
         table.update_item(key, UpdateExpression='SET #secret = :seed, #ttl = :ttl',
                           ConditionExpression='attribute_not_exists(#secret) OR #ttl <= :now',
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py F          [100%]
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py:83: in test_the_first_claim_makes_it_and_the_job_row_holds_no_secret
E   AssertionError: assert 16 == 32
E    +  where 16 = len(b'\x10\x1a\xe6B\xa3;o\xad\x8d\xdf\\\x88\xcb\x88*+')
E    +    where b'\x10\x1a\xe6B\xa3;o\xad\x8d\xdf\\\x88\xcb\x88*+' = <built-in method fromhex of type object at 0xb5b0dde3aea8>('101ae642a33b6fad8ddf5c88cb882a2b')
E    +      where <built-in method fromhex of type object at 0xb5b0dde3aea8> = bytes.fromhex
FAILED voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::TestTheKeyRow::test_the_first_claim_makes_it_and_the_job_row_holds_no_secret[deployment]
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py .          [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py .          [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py .          [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_the_first_claim_makes_it_and_the_job_row_holds_no_secret`: as its name says. This case: `deployment`. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as the fix it proposes: its regression tests red with its own change reverted; the key row's own unit tests, which the revert removes, each red on a break of its rule. Pre-judged GO by me on 75c05cd9f (voc-lead.md 10:4x).
- **Re-recorded** by voc-eval/248 on voc-lead's train 43 (at b1c802826) as 7.538.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.538.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.538.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
