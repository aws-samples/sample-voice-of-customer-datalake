---
item: 7.538.00
test: voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::test_a_job_row_from_7_535_00_seeds_the_row_with_its_own_secret
digest: 0f740543b562f398303f3a1674c0fe9f4eef5515fa40ceb59de8d8e619854313
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: b1c802826
tree: 921a6ec92b9df2cb4e2ebd4bf61b4f9d8d683d71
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::test_a_job_row_from_7_535_00_seeds_the_row_with_its_own_secret
```

## Break

A 7.535.00 job row's own secret no longer seeds the row: a new one is always made.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/runs.py b/voc-datalake/lambda/jobs/retention/runs.py
--- a/voc-datalake/lambda/jobs/retention/runs.py
+++ b/voc-datalake/lambda/jobs/retention/runs.py
@@ -479,7 +479,7 @@
     """None live (none yet, or one past its ttl): this job's (a 7.535.00 job row's own, else 32 random bytes), put
     only while none is live, so of two first claims at once (a duplicated delivery) the second reads the first's."""
     legacy = job.get(REKEY_KEY_FIELD)
-    secret = legacy if isinstance(legacy, str) and _SECRET_HEX_RE.match(legacy) else secrets.token_bytes(32).hex()
+    secret = secrets.token_bytes(32).hex()  # voc-eval break
     try:
         table.update_item(key, UpdateExpression='SET #secret = :seed, #ttl = :ttl',
                           ConditionExpression='attribute_not_exists(#secret) OR #ttl <= :now',
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py F          [100%]
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py:185: in test_a_job_row_from_7_535_00_seeds_the_row_with_its_own_secret
E   AssertionError: assert '86fb0b4ad424...531fe5b8d6862' == 'abababababab...babababababab'
E     
E     - abababababababababababababababababababababababababababababababab
E     + 86fb0b4ad424640ddb6d2ea5cd3d0fa3b7eae6e58ce30b55bd8531fe5b8d6862
FAILED voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py::test_a_job_row_from_7_535_00_seeds_the_row_with_its_own_secret
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py .          [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py .          [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_row.py .          [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_job_row_from_7_535_00_seeds_the_row_with_its_own_secret`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (38 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as the fix it proposes: its regression tests red with its own change reverted; the key row's own unit tests, which the revert removes, each red on a break of its rule. Pre-judged GO by me on 75c05cd9f (voc-lead.md 10:4x).
- **Re-recorded** by voc-eval/248 on voc-lead's train 43 (at b1c802826) as 7.538.00, for its own evaluator, voc-eval3, whose session was not on this train: a later carry (7.544.00) edited this test's chain, which moved its digest, and the earlier verdict's Break (the whole fix reverted, in three hunks) no longer places. The Break is that rule broken at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
