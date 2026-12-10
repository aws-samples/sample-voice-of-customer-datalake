---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_while_frozen_the_guards_workspace_is_refused_with_or_without_the_mark[no-mark]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_while_frozen_the_guards_workspace_is_refused_with_or_without_the_mark[no-mark]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

under the freeze only the marked workspace is refused, so default's write through the guard goes on before the mark

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -137,7 +137,7 @@
     def refuses(self, workspace: str | None) -> bool:
         """Whether a write in ``workspace`` (its id; None for the deployment's scope) is refused by this answer: under
         the freeze, the deployment's and default's (the mark's or the guard's workspace)."""
-        return self.frozen and (workspace is None or workspace in (self.marked, self.guarded))
+        return self.frozen and (workspace is None or workspace == self.marked)  # voc-eval break
 
 
 _NOT_FROZEN: Final = FreezeState(frozen=False)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py F              [100%]
voc-datalake/lambda/shared/test/test_deployment_freeze.py:222: in test_while_frozen_the_guards_workspace_is_refused_with_or_without_the_mark
E   AssertionError: assert False is True
E    +  where False = <function write_refused at 0xe63c08ae03b0>('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA')
E    +    where <function write_refused at 0xe63c08ae03b0> = deployment_freeze.write_refused
FAILED voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_while_frozen_the_guards_workspace_is_refused_with_or_without_the_mark[no-mark]
========================= 1 failed, 1 warning in 0.40s =========================
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** While frozen the guards workspace is refused with or without the mark.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (under the freeze only the marked workspace is refused, so default's write through the guard goes on before the mark), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
