---
item: 7.392.00
test: voc-datalake/lambda/agents/test/test_principal_mutation.py::TestEveryCallNamesTheRunsWorkspace::test_a_claim_that_is_no_workspace_id_refuses_the_call_with_nothing_sent[empty]
digest: 72ccc66478334df16c7845429915e3daa41bb795465a3fe41ed7abd9bcd01cbc
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

S12a-2's agent part, plumbing for the runs that 3g3-r moves into workspaces: principal's call into the domain routes names the run's workspace as its X-Workspace-Id whenever its claims carry one, so…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/agents/test/test_principal_mutation.py::TestEveryCallNamesTheRunsWorkspace::test_a_claim_that_is_no_workspace_id_refuses_the_call_with_nothing_sent[empty]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 15's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at de1b9b9d9.

## Break

A claim that is no workspace id is sent as the header instead of refusing.

```diff
diff --git a/voc-datalake/lambda/agents/principal.py b/voc-datalake/lambda/agents/principal.py
--- a/voc-datalake/lambda/agents/principal.py
+++ b/voc-datalake/lambda/agents/principal.py
@@ -88,7 +88,7 @@
     if WORKSPACE_CLAIM not in claims:
         return {}
     workspace = claims[WORKSPACE_CLAIM]
-    if not is_workspace_id(workspace):
+    if False:
         raise DelegationUnavailable('the run names no workspace it may call in')
     return {'workspace': workspace}
 
```

## Red

```
collected 1 item
voc-datalake/lambda/agents/test/test_principal_mutation.py F             [100%]
voc-datalake/lambda/agents/test/test_principal_mutation.py:221: in test_a_claim_that_is_no_workspace_id_refuses_the_call_with_nothing_sent
E   Failed: DID NOT RAISE DelegationUnavailable
FAILED voc-datalake/lambda/agents/test/test_principal_mutation.py::TestEveryCallNamesTheRunsWorkspace::test_a_claim_that_is_no_workspace_id_refuses_the_call_with_nothing_sent[empty]
========================= 1 failed, 1 warning in 0.17s =========================
```

## Green

After `principal.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/test/test_principal_mutation.py .             [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_principal_mutation.py .             [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_principal_mutation.py .             [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A claim that is no workspace id refuses the call with nothing sent.
- **Real path.** The real agents' call (`agents/principal.py`) and the dry run's check of it, run in process with the delegate's invoke replaced by a stand-in that fails the test if reached; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a claim that is no workspace id is sent as the header instead of refusing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/244 on voc-lead's train 15 as 7.392.00 (at de1b9b9d9, tree ac79cf73), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.392.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
