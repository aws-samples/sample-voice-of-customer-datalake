---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive_file_modes.py::test_a_fresh_file_is_its_users_alone_whatever_the_umask
digest: 48523f7f23c244f0525f28d5839a15ab1a7b3d267a3d47bcfeb964bfe3cb359f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-lead/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive_file_modes.py::test_a_fresh_file_is_its_users_alone_whatever_the_umask
```



## Break

A fresh file is written 0o644 (readable by others), not 0o600.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -540,7 +540,7 @@
         view = view[written:]
 
 
-def _fresh(path: Path, body: bytes, mode: int = 0o600) -> None:
+def _fresh(path: Path, body: bytes, mode: int = 0o644) -> None:  # voc-eval break
     """``body`` as ``path``'s whole content, in a file of its own: the name unlinked first (a link there, to the
     ledger or anything else, is only a name), then made anew, never through a link, readable by its user alone (the
     out file and the old arm's bundle are the operator's)."""
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive_file_modes.py F [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive_file_modes.py:22: in test_a_fresh_file_is_its_users_alone_whatever_the_umask
E   assert [420, 420] == [384, 384]
E     
E     At index 0 diff: 420 != 384
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive_file_modes.py::test_a_fresh_file_is_its_users_alone_whatever_the_umask
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive_file_modes.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive_file_modes.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive_file_modes.py . [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** A fresh file is its users alone whatever the umask.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a fresh file is written 0o644 (readable by others), not 0o600), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's CodeQL fix for 7.613.00 (voc-lead-7613-codeql.patch, pre-judged GO) at ab80989d4. The break is the one this test was pre-judged on.
