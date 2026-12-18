---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_bedrocks_client_that_cannot_be_built_is_refused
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_bedrocks_client_that_cannot_be_built_is_refused
```



## Break

Bedrock's client that cannot be built falls back to the fake.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -1158,7 +1158,7 @@
     try:
         return sends.watch(bedrock(arguments.region)), sends
     except Exception as error:   # botocore's own errors (no region, no profile) refused by kind
-        raise ValueError(f"Bedrock's client could not be built ({type(error).__name__})") from error
+        return FakeModel(), None  # voc-eval break
 
 
 def _run(arguments: argparse.Namespace, ledger: Ledger, arms: Arms, cases: tuple[Case, ...],
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:679: in test_bedrocks_client_that_cannot_be_built_is_refused
E   assert (0, True, False) == (2, False, True)
E     
E     At index 0 diff: 0 != 2
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_bedrocks_client_that_cannot_be_built_is_refused
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

## Reasons

- **Tests the item.** Bedrocks client that cannot be built is refused.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (bedrock's client that cannot be built falls back to the fake), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
