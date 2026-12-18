---
item: 7.613.00
test: voc-datalake/lambda/shared/test/test_document_versions.py::test_every_lease_read_takes_the_lease_clock
digest: b419bd49018ad2a8c45167b5a891d45a9600fe92dde9b875d1d3886b49368ec7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_document_versions.py::test_every_lease_read_takes_the_lease_clock
```



## Break

The lease's active check reads the wall clock.

```diff
diff --git a/voc-datalake/lambda/shared/document_versions.py b/voc-datalake/lambda/shared/document_versions.py
--- a/voc-datalake/lambda/shared/document_versions.py
+++ b/voc-datalake/lambda/shared/document_versions.py
@@ -526,7 +526,7 @@
         and bool(owner)
         and isinstance(expires_at, (int, Decimal))
         and not isinstance(expires_at, bool)
-        and int(expires_at) >= _epoch()
+        and int(expires_at) >= int(time.time())  # voc-eval break
     )
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_versions.py F              [100%]
voc-datalake/lambda/shared/test/test_document_versions.py:935: in test_every_lease_read_takes_the_lease_clock
E   AssertionError: assert ['line 529: time.time'] == []
E     
E     Left contains one more item: 'line 529: time.time'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_document_versions.py::test_every_lease_read_takes_the_lease_clock
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `document_versions.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_versions.py .              [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_versions.py .              [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_versions.py .              [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

## Reasons

- **Tests the item.** Every lease read takes the lease clock.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the lease's active check reads the wall clock), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's flaky-test causes (e795fb958..9230f5b79, pre-judged GO) at ab80989d4.
