---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_the_cache_reads_at_most_once_in_30_seconds_and_sees_a_freeze_set_inside_the_window_after_it
digest: 80489debdadfd1f11b8373c7af822cc2b9204921db4cb49a510a021d1de38d8c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_the_cache_reads_at_most_once_in_30_seconds_and_sees_a_freeze_set_inside_the_window_after_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

the freeze cache keeps its answer for twice the 30 seconds, so a freeze set inside the window is not seen when it ends

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -257,7 +257,7 @@
 
     def state(self) -> FreezeState:
         now = self._clock()
-        if self._read_at is not None and self._read_at <= now < self._read_at + self._ttl:
+        if self._read_at is not None and self._read_at <= now < self._read_at + 2 * self._ttl:  # voc-eval break
             return self._value
         if self._read():
             value = FreezeState(frozen=True, marked=self._marked(), guarded=self._guarded())
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py F              [100%]
voc-datalake/lambda/shared/test/test_deployment_freeze.py:97: in test_the_cache_reads_at_most_once_in_30_seconds_and_sees_a_freeze_set_inside_the_window_after_it
E   assert False is True
E    +  where False = FreezeState(frozen=False, marked=None, guarded=None, moved=False, failure=None).frozen
E    +    where FreezeState(frozen=False, marked=None, guarded=None, moved=False, failure=None) = state()
E    +      where state = <shared.deployment_freeze.FreezeCache object at 0xe85e7b35d810>.state
FAILED voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_the_cache_reads_at_most_once_in_30_seconds_and_sees_a_freeze_set_inside_the_window_after_it
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The cache reads at most once in 30 seconds and sees a freeze set inside the window after it.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the freeze cache keeps its answer for twice the 30 seconds, so a freeze set inside the window is not seen when it ends), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.551.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports, which moved its digest. The Break is the earlier verdict's own changed lines, refitted to the file as it is now (only their context moved). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
