---
item: 7.294.00
test: voc-datalake/lambda/api/test/test_shared_until_switched.py::test_each_engagement_write_is_refused_from_a_workspace_other_than_default[new-person-switch-on]
digest: b69e94bf73de4e485dd1462b74c3cc3c98e0952a6d36afd228085180163e07f5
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

3h-S12a-1, the projects' switch: `-c workspacesNative=true` sets `PROJECTS_RESOLVE=true` on every Lambda, which `project_request_scope.RESOLVE` reads once at start (exactly `true`; anything else, absent included, is off); with it on a project route not per workspace yet answers a 409 `not_per_workspace_yet` naming its slice (only `/projects/library` and below, and the reviewer routes, resolve their own scope); the other shared stores (people, a Promote, the automations) stay refused in any workspace, default too, until they are split; `projects_shared` tells the web app whether a workspace still shares the projects; the stream reads the same switch.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_shared_until_switched.py::test_each_engagement_write_is_refused_from_a_workspace_other_than_default[new-person-switch-on]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 2c21dbb4c, the carry's base.

## Break

The projects' switch alone ends every shared store's refusal (people, a Promote, the automations too).

```diff
diff --git a/voc-datalake/lambda/shared/project_request_scope.py b/voc-datalake/lambda/shared/project_request_scope.py
--- a/voc-datalake/lambda/shared/project_request_scope.py
+++ b/voc-datalake/lambda/shared/project_request_scope.py
@@ -150,7 +150,7 @@
     the switch on default is refused too, its projects being its own; once those stores are split nothing is refused
     or resolved here. The workspace is resolved as the request names it (the one 404 for one it may
     not enter); a workspace that took the slug ``default`` before it was reserved reads as default."""
-    if SHARED_STORES_SPLIT:
+    if SHARED_STORES_SPLIT or RESOLVE:
         return
     context = request_workspace(dict(event), WORKSPACE_FAULT, elevate=False)
     # (with the projects' switch on, default too: its projects are its own then, and these stores read the deployment's)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_shared_until_switched.py F             [100%]
voc-datalake/lambda/api/test/test_shared_until_switched.py:110: in test_each_engagement_write_is_refused_from_a_workspace_other_than_default
E   AssertionError: assert (201, {'perso...y': '', ...}}) == (400, {'succe...y_workspace'})
E     
E     At index 0 diff: 201 != 400
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_shared_until_switched.py::test_each_engagement_write_is_refused_from_a_workspace_other_than_default[new-person-switch-on]
========================= 1 failed, 1 warning in 0.76s =========================
```

## Green

After `project_request_scope.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_shared_until_switched.py .             [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_shared_until_switched.py .             [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_shared_until_switched.py .             [100%]
========================= 1 passed, 1 warning in 1.16s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each engagement write is refused from a workspace other than default.
- **Real path.** The real projects and workspaces handlers (`lambda_handler` and the suites' `call`), the request scope (`shared/project_request_scope.py`) and the stream's rule file as the repository holds it, over the suites' moto worlds; nothing of the rule under test mocked (the switch itself patched as the suites do).
- **Not a tautology.** The expected statuses, codes, sentences and flags are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (the projects' switch alone ends every shared store's refusal (people, a Promote, the automations too)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.294.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.294.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
