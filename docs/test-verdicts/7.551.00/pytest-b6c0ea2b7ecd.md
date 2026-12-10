---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_with_no_freeze_and_a_mark_a_write_naming_no_workspace_goes_on_and_the_mark_is_not_read
digest: d8d0d37907d8e3518dd275bbdabe9ff528fcec40bd869f96349f125c2f41cd42
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 0016572fe
tree: 10a609b63fa153e73ed4d3721965ff7a1d40c5fb
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3-2: the cut-over mark's step 1, and step 4's read-only default (docs/multi-workspace.md, "The cut-over mark").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_with_no_freeze_and_a_mark_a_write_naming_no_workspace_goes_on_and_the_mark_is_not_read
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

the cache reads the cut-over's mark before it knows whether the freeze stands, so the mark is read with no freeze

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -179,9 +179,9 @@
         now = self._clock()
         if self._read_at is not None and self._read_at <= now < self._read_at + self._ttl:
             return self._value
-        value = _NOT_FROZEN
+        value, marked = _NOT_FROZEN, self._marked()  # voc-eval break
         if self._read():
-            value = FreezeState(frozen=True, marked=self._marked(), guarded=self._guarded())
+            value = FreezeState(frozen=True, marked=marked, guarded=self._guarded())
         self._value, self._read_at = value, now
         return value
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py F              [100%]
voc-datalake/lambda/shared/test/test_deployment_freeze.py:175: in test_with_no_freeze_and_a_mark_a_write_naming_no_workspace_goes_on_and_the_mark_is_not_read
E   assert 1 == 0
E    +  where 1 = <shared.test.freeze_fixtures.Reads object at 0xedbeb7af0cd0>.count
E    +    where <shared.test.freeze_fixtures.Reads object at 0xedbeb7af0cd0> = <shared.test.freeze_fixtures.Reads object at 0xedbeb7c56f90>.marks
FAILED voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_with_no_freeze_and_a_mark_a_write_naming_no_workspace_goes_on_and_the_mark_is_not_read
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** With no freeze and a mark a write naming no workspace goes on and the mark is not read.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the cache reads the cut-over's mark before it knows whether the freeze stands, so the mark is read with no freeze), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
