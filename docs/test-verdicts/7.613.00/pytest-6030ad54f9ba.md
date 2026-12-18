---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_credentials_beyond_the_home_also_refuse_a_bedrock_run[password-home]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_credentials_beyond_the_home_also_refuse_a_bedrock_run[password-home]'
```



## Break

The password database's home is not checked for credentials.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -975,7 +975,7 @@
     database's home, the files ``CREDENTIAL_VARIABLES`` name, and git's credential helper when one is set (on a Mac
     usually the Keychain, which no file shows). Of these only, not every place a credential can be: an instance role
     answers on any EC2 machine (said in ``--help``)."""
-    roots = sorted({Path.home(), password_home()})
+    roots = [Path.home()]  # voc-eval break
     found = sorted({f'~/{name}' if len(roots) == 1 else f'{root}/{name}' for root in roots for name in CREDENTIAL_PATHS
                     if (root / name).exists() and os.access(root / name, os.R_OK)})
     found += [f'${name}' for name in CREDENTIAL_VARIABLES
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:843: in test_credentials_beyond_the_home_also_refuse_a_bedrock_run
E   AssertionError: assert (0, ['global....-sonnet-5-5']) == (2, [])
E     
E     At index 0 diff: 0 != 2
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_credentials_beyond_the_home_also_refuse_a_bedrock_run[password-home]
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

## Reasons

- **Tests the item.** Credentials beyond the home also refuse a bedrock run.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the password database's home is not checked for credentials), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
