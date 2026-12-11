---
item: 7.544.00
test: voc-datalake/lambda/jobs/retention/test/test_rekey_key_when_rekeying.py::test_an_erasure_that_reaches_no_board_takes_no_secret[author-Jane Doe-None]
digest: 29f24398d00b2dd36f6852cb0afecc5abd35a1e0d6291e1ac3029b5e90759c0a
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

7.538.00's follow-ups from its carry.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_rekey_key_when_rekeying.py::test_an_erasure_that_reaches_no_board_takes_no_secret[author-Jane Doe-None]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 43's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b1c802826.

## Break

Every erasure takes a re-key secret, not only one that re-keys the boards.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -534,7 +534,7 @@
     # (``boards.applies``, 7.544.00): the others never run the boards phase, its one reader.
     run['erasure_id'] = erasure_of(job)
     run[retention.REKEY_KEY_FIELD] = (take_rekey_key(aggregates_table, partition, job, datetime.now(UTC))
-                                      if boards.applies(run) else None)
+                                      if True else None)  # voc-eval break
     if scope is None and run.get(AS_DEPLOYMENT_OF):
         raise ValueError("The deployment's own job was carried as a default's")   # only a default's job flips
     if scope is not None and _as_the_deployment(run, scope, workspaces):
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_when_rekeying.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_rekey_key_when_rekeying.py:49: in test_an_erasure_that_reaches_no_board_takes_no_secret
E   AssertionError: assert [{'pk': 'JOB#...1796990400')}] == []
E     
E     Left contains one more item: {'pk': 'JOB#erasure', 'sk': 'REKEY#er_0123456789ab', 'ttl': Decimal('1796990400')}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_rekey_key_when_rekeying.py::test_an_erasure_that_reaches_no_board_takes_no_secret[author-Jane Doe-None]
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_when_rekeying.py . [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_when_rekeying.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_rekey_key_when_rekeying.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An erasure that reaches no board takes no secret.
- **Real path.** The real erasure start (lambda/api/settings_handler.py) through its route on moto, and the real retention job's setup (lambda/jobs/retention/handler.py) on moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (every erasure takes a re-key secret, not only one that re-keys the boards), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 43 as 7.544.00 (at b1c802826, tree 921a6ec9), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.544.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.544.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
