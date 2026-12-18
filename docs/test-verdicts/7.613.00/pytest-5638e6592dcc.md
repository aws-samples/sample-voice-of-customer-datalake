---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_an_untracked_file_is_hashed_as_git_holds_it_and_bounded[link]
digest: 0b58994f847bf304541b8c486ffbc3a8e1d2ce7a412f4c68866ba18d1351aa5a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 12f9613e8
tree: 8fe7cd1c1358ea4b63c8234135815ab02b17785c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_an_untracked_file_is_hashed_as_git_holds_it_and_bounded[link]'
```



## Break

An untracked link is read as nothing git holds.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -186,7 +186,7 @@
     None for anything else (a pipe, a device, a file too large). Opened once, never through a link and never waiting,
     and judged by what was opened (a file swapped after a look is never read past the bound)."""
     if stat.S_ISLNK(path.lstat().st_mode):
-        return b'link:' + os.fsencode(os.readlink(path))
+        return None  # voc-eval break
     try:
         fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
     except OSError:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:1106: in test_an_untracked_file_is_hashed_as_git_holds_it_and_bounded
E   AssertionError: assert [None] == ['6a1ecbedd00...2f928f218e81']
E     
E     At index 0 diff: None != '6a1ecbedd00767b9428a239e85b02910ebbf07f73ab20151fb8e2f928f218e81'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_an_untracked_file_is_hashed_as_git_holds_it_and_bounded[link]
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
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

## Reasons

- **Tests the item.** An untracked file is hashed as git holds it and bounded.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (an untracked link is read as nothing git holds), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00 (at 12f9613e8, tree 8fe7cd1c): train 7.614.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
