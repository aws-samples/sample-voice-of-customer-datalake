---
item: 7.613.00
test: voc-datalake/lambda/shared/test/test_document_versions.py::test_a_held_lease_clock_keeps_the_lease_through_a_slow_step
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_document_versions.py::test_a_held_lease_clock_keeps_the_lease_through_a_slow_step
```



## Break

The lease's reads ignore a held clock (the wall clock always).

```diff
diff --git a/voc-datalake/lambda/shared/document_versions.py b/voc-datalake/lambda/shared/document_versions.py
--- a/voc-datalake/lambda/shared/document_versions.py
+++ b/voc-datalake/lambda/shared/document_versions.py
@@ -114,7 +114,7 @@
 
 def _epoch() -> int:
     """The migration lease's now, whole epoch seconds: ``_LEASE_CLOCK`` when a caller holds it, else the wall clock."""
-    return int((_LEASE_CLOCK or time.time)())
+    return int(time.time())  # voc-eval break
 
 
 def _project_accepts_writes(table, project_id: str, *, workspace: WorkspaceScope | None) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_versions.py F              [100%]
voc-datalake/lambda/shared/test/test_document_versions.py:904: in test_a_held_lease_clock_keeps_the_lease_through_a_slow_step
E   AssertionError: assert ('Document ve...etry.', False) == (None, True)
E     
E     At index 0 diff: 'Document version migration lease was lost. Please retry.' != None
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_document_versions.py::test_a_held_lease_clock_keeps_the_lease_through_a_slow_step
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `document_versions.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_versions.py .              [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_versions.py .              [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_versions.py .              [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

- **Tests the item.** A held lease clock keeps the lease through a slow step.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the lease's reads ignore a held clock (the wall clock always)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's flaky-test causes (e795fb958..9230f5b79, pre-judged GO) at ab80989d4.
