---
item: 7.613.00
test: voc-datalake/lambda/shared/test/test_document_versions.py::test_the_lease_reads_the_wall_clock_while_no_caller_holds_it
digest: 43e8dc2112e77989d960ffb4cfda0b0644e654b9c30bc1833243b7ef11f10952
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_document_versions.py::test_the_lease_reads_the_wall_clock_while_no_caller_holds_it
```



## Break

The lease's clock is held in production (the wall clock read once, at import).

```diff
diff --git a/voc-datalake/lambda/shared/document_versions.py b/voc-datalake/lambda/shared/document_versions.py
--- a/voc-datalake/lambda/shared/document_versions.py
+++ b/voc-datalake/lambda/shared/document_versions.py
@@ -93,7 +93,7 @@
 #: (``time.time``, which a test may patch); a test that runs whole routes on a worker that may be starved holds it
 #: (the cross-workspace grid), so a step slower than the lease never loses a lease it holds. Only the lease's own
 #: reads (``_epoch``) take it; the rows' own times do not.
-_LEASE_CLOCK: Callable[[], float] | None = None
+_LEASE_CLOCK: Callable[[], float] | None = (lambda held=time.time(): held)  # voc-eval break
 
 _TRANSIENT_TRANSACTION_REASONS = frozenset({
     TRANSACTION_CONFLICT,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_versions.py F              [100%]
voc-datalake/lambda/shared/test/test_document_versions.py:949: in test_the_lease_reads_the_wall_clock_while_no_caller_holds_it
E   assert <function <lambda> at 0xff9d6452dc70> is None
E    +  where <function <lambda> at 0xff9d6452dc70> = document_versions._LEASE_CLOCK
FAILED voc-datalake/lambda/shared/test/test_document_versions.py::test_the_lease_reads_the_wall_clock_while_no_caller_holds_it
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `document_versions.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_versions.py .              [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_versions.py .              [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_versions.py .              [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

## Reasons

- **Tests the item.** The lease reads the wall clock while no caller holds it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the lease's clock is held in production (the wall clock read once, at import)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's flaky-test causes (e795fb958..9230f5b79, pre-judged GO) at ab80989d4.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
