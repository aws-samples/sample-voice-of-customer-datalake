---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_partial_left_as_a_link_is_replaced_never_written_through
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_partial_left_as_a_link_is_replaced_never_written_through
```



## Break

The out file is written through a link left at its name (no unlink, no O_NOFOLLOW).

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -544,8 +544,8 @@
     """``body`` as ``path``'s whole content, in a file of its own: the name unlinked first (a link there, to the
     ledger or anything else, is only a name), then made anew, never through a link."""
     with contextlib.suppress(FileNotFoundError):
-        path.unlink()
-    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
+        pass  # voc-eval break
+    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
     try:
         _write_all(fd, body)
     finally:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:742: in test_a_partial_left_as_a_link_is_replaced_never_written_through
E   assert (0, '{\n "sch...: []\n}\n', 1) == (0, 'keep', 1)
E     
E     At index 1 diff: '{\n "schema": "voc-bench-run/1",\n "tree": {\n  "commit": "0000000000000000000000000000000000000000",\n  "changes": false\n },\n "arm": "a",\n "bundle": "voc-datalake/lambda/shared/orchestration_bundle.json",\n "bundle_sha256": "1cdcab62e4ba567b2475866ad60026fe02a4591dccfbc9de530e5f8ff3c6c320",\n "old_bundle": "",\n "models": "bedrock",\n "region": "us-west-2",\n "user": "q
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_partial_left_as_a_link_is_replaced_never_written_through
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

## Reasons

- **Tests the item.** A partial left as a link is replaced never written through.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the out file is written through a link left at its name (no unlink, no O_NOFOLLOW)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
