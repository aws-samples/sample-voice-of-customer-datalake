---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_git_credential_helper_is_seen_for_every_url_or_for_one[for-one-url]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_git_credential_helper_is_seen_for_every_url_or_for_one[for-one-url]'
```



## Break

A credential helper for one URL is not seen.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -992,7 +992,7 @@
     too). For the helpers, per setting the last value decides, an empty one resetting it (stricter than git, which
     lets an empty generic helper reset a URL's too); a setting git cannot be asked about counts as set."""
     try:
-        helpers = _git(REPOSITORY, 'config', '--get-regexp', r'^credential\..*helper$')
+        helpers = _git(REPOSITORY, 'config', '--get-regexp', r'^credential\.helper$')  # voc-eval break
         tokens = _git(REPOSITORY, 'config', '--get-regexp',
                       r'^(url\..*\.(push)?insteadof|http\.(.*\.)?extraheader|remote\..*\.(push)?url)$')
     except ValueError:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:824: in test_a_git_credential_helper_is_seen_for_every_url_or_for_one
E   AssertionError: [('config', '--get-regexp', '^credential\\.helper$'), ('config', '--get-regexp', '^(url\\..*\\.(push)?insteadof|http\\.(.*\\.)?extraheader|remote\\..*\\.(push)?url)$')]
E   assert False == True
E    +  where False = REAL_GIT_HELPER()
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_git_credential_helper_is_seen_for_every_url_or_for_one[for-one-url]
========================= 1 failed, 1 warning in 0.35s =========================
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

- **Tests the item.** A git credential helper is seen for every url or for one.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a credential helper for one URL is not seen), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00 (at 12f9613e8, tree 8fe7cd1c): train 7.614.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
