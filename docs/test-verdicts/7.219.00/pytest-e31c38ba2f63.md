---
item: 7.219.00
test: voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_every_call_passes_its_workspace
digest: 4b185ed8ae7d3eb9383a197483818eb11cd56be476c46c946a2a34f385b1ff1e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The participants' stores (their keys, people, lists, asks, intake and erasure) and the Documents Library's keys join the keyword guard (S1c-a): each takes `workspace` keyword-only with no default, every caller names its scope (the deployment's routes `workspace=None`, the default they took before), and the ratchet of literal Nones counts each one, so a call that names no scope, or a workspace call spelled as the deployment's, fails the guard instead of reading or writing the deployment's rows.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_every_call_passes_its_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

A project-store call drops its `workspace=` keyword (the onboarding's objectives read).

```diff
diff --git a/voc-datalake/lambda/shared/onboarding.py b/voc-datalake/lambda/shared/onboarding.py
--- a/voc-datalake/lambda/shared/onboarding.py
+++ b/voc-datalake/lambda/shared/onboarding.py
@@ -261,7 +261,7 @@
         # until then, in a workspace too, as before. (A platform admin who entered a workspace without being a member
         # gets its scope here but the one 404 on that route, so the step never ticks for them there.)
         objectives_scope = scope if project_request_scope.RESOLVE else None
-        return bool(get_my_context(table, sub, workspace=objectives_scope)['objectives'])
+        return bool(get_my_context(table, sub)['objectives'])
     return _has_a_row(table, scope, test_responses_partition(scope))
 
 
```

## Red

```
_____________________ test_every_call_passes_its_workspace _____________________
<scratch>/voc-datalake/lambda/shared/test/test_project_workspace_keyword.py:788: in test_every_call_passes_its_workspace
    assert not findings, ('a project store is called without its scope: pass `workspace=` (None for the '
E   AssertionError: a project store is called without its scope: pass `workspace=` (None for the deployment, the resolved scope in a workspace): 1 calls
E     lambda/shared/onboarding.py:264: shared.company_context.get_my_context is called without workspace=
E   assert not ['lambda/shared/onboarding.py:264: shared.company_context.get_my_context is called without workspace=']
FAILED <scratch>/voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_every_call_passes_its_workspace
============================== 1 failed in 10.17s ==============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_every_call_passes_its_workspace
============================== 1 passed in 10.41s ==============================
```

```
============================== 1 passed in 9.71s ===============================
```

```
============================== 1 passed in 10.10s ==============================
```

## Reasons

- **Tests the item.** Every call into a guarded store names its `workspace`.
- **Real path.** The guard's real scan of the repository's own source (its AST over GUARDED's modules and their callers): the test reads the product files themselves, nothing mocked.
- **Not a tautology.** The expected answer is the scan's finding over the real files; the ratchet's counts are the test file's literals.
- **Fails on the break.** With the break (the lists route's `all_lists(_table())` names no scope (its `workspace=None` dropped)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/125 on voc-lead's carry of voc-mp-c's 27aef2922 as 7.219.00 (tree 27b6773b, at f3f39985c), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/131 on voc-lead's carry of voc-mp-c's c99f939c7 as 7.224.00 (tree cd4962a6, at 1a008d39b): its file or one it imports changed (S1c-b's calls name `workspace`), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/131 after voc-lead's two landing fixes on 7.224.00 (tree bfb0f5c0, at 1a008d39b: a shared store stub in memory_fixtures.py, and agents_store's write_last_run_status with the guard's counts moved), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b): its file moved its helpers into the shared test modules (api/test/workspace_route_cases.py, jobs/test/workspace_stores.py) or the guard's ratchet moved, which moved its digest; this test's own body is unchanged (or calls the moved helper by its new name). The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/180 on voc-lead's carry of voc-mp-c's 935a93f0e as 7.267.00 (tree fdadbe2a, at 13c9b42a2): its file or one it imports changed (S1c-c's guard part joins Radar's stores, its scan job and the category gate to the guard, and its callers name `workspace`), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/182 on voc-lead's carry of 3h-S9 (c969adb98 + 07107b78f) as 7.268.00 (tree 468f3c61, at e9a8a54db): the guard's file changed (S9's `mcp_workspace_pin.py` joins the ratchet and the consent routes' entry goes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/194 on voc-lead's carry of the email probes as 7.276.00 (tree 74215924, at 33fa45225): its file or one it imports changed (the participants routes' non-administrator answers, and the guard's ratchet for participants_routes.py 25 -> 26), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/208 on voc-lead's carry of voc-mp-e's ask cancel, delete and dry run as 7.287.00 (tree 98e55fcb, at 8c628a660): its file or one it imports changed (the asks' new routes and the guard's ratchets), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/217 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree fdd2f844, at 8d7e16989): voc-lead's landing fix moved the link's and the person's create list check into `participants_access.own_lists` and its keyword-ratchet count, which moved its file or the code under it. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/222 on voc-lead's carry of voc-mp-h's voice and Validate slices (7.295.00, 7.296.00; tree 1b1d6f80, at 5ab4a9878): its file changed (the ratchet's counts for the voice and Validate modules), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices (7.297.00-7.299.00; tree 7074298d, at dd26f0997): its file changed (the prototypes' pins, store and delete take their workspace; the ratchets' counts), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices (7.297.00-7.299.00; tree 65319a22, at dd26f0997): its file changed (the prototypes' pins, store and delete take their workspace; the ratchets' counts), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 (7.306.00, 7.307.00; at 1af767042): its file grew with the migration's new readers and their tests, which moved its digest. Its earlier break's code moved, so the break is on the same rule at its new place. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 10's frozen 6aea60dc2 (voc-mp-g's 7.370.00 to 7.372.00 edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.219.00, for its own evaluator (voc-eval3), at our split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 19 (at c9289346d) as 7.219.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.219.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.219.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 29 (at e1b8b3850) as 7.219.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 31 (at 698db5706) as 7.219.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 36 (at ec9a1890a) as 7.219.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.219.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.219.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.219.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.219.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.219.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
