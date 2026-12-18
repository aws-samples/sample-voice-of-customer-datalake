---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_sessions_why_names_no_account_or_role
digest: 555c4e14e4f11b4c6308cd94c5cc3c08fed3e331f7c18e78264b2f624fdffaaa
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's two of 12-17: an erasure of one person by source id can be started in every workspace, a source with no profile included; and an erasure panel left open across M3's move reads the move ag…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_sessions_why_names_no_account_or_role
```



## Break

A session's why is kept unmasked.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -827,7 +827,7 @@
             session = Session(arm=plan.arm, bundle=plan.bundle, bundle_sha256=plan.bundle_sha256, case=case.id,
                               role=ROLE_OF[case.kind], skill=skill_label(skill.name, skill.version), model=skill.model,
                               effort=skill.effort or '', repeat=repeat, ending=metered.ending(result),
-                              passed=result.passed, why=masked(result.why), tokens_in=metered.tokens_in,
+                              passed=result.passed, why=result.why, tokens_in=metered.tokens_in,  # voc-eval break
                               tokens_out=metered.tokens_out, usd=metered.usd,
                               seconds=round(time.monotonic() - started, 1), resent=metered.resent,
                               throttles=metered.throttles)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:505: in test_a_sessions_why_names_no_account_or_role
E   AssertionError: the candidate failed: PermissionError: User: arn:aws:sts::123456789012:assumed-role/runner/someone is not authorized (account 123456789012)
E   assert (True, True, False, True) == (False, False, True, True)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_sessions_why_names_no_account_or_role
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

## Reasons

- **Tests the item.** A sessions why names no account or role.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a session's why is kept unmasked), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
