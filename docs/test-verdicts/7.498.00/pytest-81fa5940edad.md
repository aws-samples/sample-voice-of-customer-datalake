---
item: 7.498.00
test: voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py::TestAWorkspacesOwnErasure::test_it_reaches_that_workspace_s_personas_only
digest: 50fc299c4bb9f8eb936f11ea1310d32a750096d12fdbcec3885ad9054bdee990
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The D5 bug rows, part 2: an erasure by email takes the person off the last fields TENETS.md D5 named as not stripped that an address leads to: a copied persona's copier, plan mode's approver, and a d…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py::TestAWorkspacesOwnErasure::test_it_reaches_that_workspace_s_personas_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 34's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 740b2ee67.

## Break

the personas walk skips the persona library in a workspace's scope: a workspace's own erasure leaves its library copy naming the person

```diff
diff --git a/voc-datalake/lambda/jobs/retention/person_walks.py b/voc-datalake/lambda/jobs/retention/person_walks.py
--- a/voc-datalake/lambda/jobs/retention/person_walks.py
+++ b/voc-datalake/lambda/jobs/retention/person_walks.py
@@ -157,7 +157,7 @@
     if not part['listed']:
         page = registry_page(view, scope, part['from'])
         return {**part, 'ids': page.ids, 'from': page.following, 'listed': page.following is None}
-    if not part['library']:
+    if not part['library'] and scope is None:  # voc-eval break
         return {**part, 'ids': [COMPANY_PERSONAS_CONTAINER], 'library': True}
     return None
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ TestAWorkspacesOwnErasure.test_it_reaches_that_workspace_s_personas_only ___
voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py:147: in test_it_reaches_that_workspace_s_personas_only
    assert _copiers(aws, WS) == (None, None)
E   AssertionError: assert (None, '10c7a...bd7a6840682b') == (None, None)
E     
E     At index 1 diff: '10c7a5d2-b0d5-437a-8b0a-bd7a6840682b' != None
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"WARNING","location":"_first_day:165","message":"Workspace erasure Scans voc-feedback: its workspace names no creation time","timestamp":"2026-12-09 12:00:00,403+0000","service":"test-voc","job_id":"er_00000000c0de","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
WARNING  test-voc:item_walk.py:165 Workspace erasure Scans voc-feedback: its workspace names no creation time
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py::TestAWorkspacesOwnErasure::test_it_reaches_that_workspace_s_personas_only
============================== 1 failed in 0.59s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py . [100%]

============================== 1 passed in 0.51s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py . [100%]

============================== 1 passed in 0.53s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py . [100%]

============================== 1 passed in 0.52s ===============================
```

## Reasons

- **Tests the item.** It reaches that workspace s personas only.
- **Real path.** The real retention worker's erasure by email (lambda/jobs/retention/person_walks.py, person_fields.py, engineering_actors.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the personas walk skips the persona library in a workspace's scope: a workspace's own erasure leaves its library copy naming the person), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 34 as 7.498.00 (at 740b2ee67, tree 1b6b4f4f), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
