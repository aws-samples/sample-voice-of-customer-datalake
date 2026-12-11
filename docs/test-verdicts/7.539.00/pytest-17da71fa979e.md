---
item: 7.539.00
test: voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_the_deployments_erasure_by_email_walks_them_after_its_projects_a_workspaces_job_never
digest: 834b1075561cede83bd8b3d9d0ba17f25cb668de26c3e1a0247bd676416a6e19
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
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

3h-M3, before M3's first real run (decided 2026-12-10, 7.533.00's Named, not fixed): while M3's freeze row stands and its mark names default, the deployment's erasure by email reaches default's saved review link rows (step 5's review-links route saves each deployment link it routes, whole, for M4's rollback). So no erasure passes them by, whatever the hold does, and a rollback never writes an erased address back from them.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_the_deployments_erasure_by_email_walks_them_after_its_projects_a_workspaces_job_never
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

the saved links phase is put before the live links' projects phase instead of after it (Refitted at train 44, 3fe4e1720: 7.546.00 reworded the comment the earlier hunk held and pinned the order after every people phase, so the break is my 7.571.00 pre-judge's: the saved links walked before the projects, the participants and the inbox's senders.)

```diff
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1271,5 +1271,5 @@
-    phases.extend(projects_phase)
-    # 7.539.00: default's saved review link rows (saved_links.py), while M3's freeze stands, after the people phases
-    # that walk the live links (the projects, the participants, the inbox's senders)
-    if saved_links.applies(walk.run, walk.tables):
-        phases.append(PHASE_SAVED_LINKS)
+    # 7.539.00: default's saved review link rows (saved_links.py), while M3's freeze stands, after the people phases
+    # that walk the live links (the projects, the participants, the inbox's senders)
+    if saved_links.applies(walk.run, walk.tables):
+        phases.append(PHASE_SAVED_LINKS)
+    phases.extend(projects_phase)
```

## Red

```
_ test_the_deployments_erasure_by_email_walks_them_after_its_projects_a_workspaces_job_never _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py:200: in test_the_deployments_erasure_by_email_walks_them_after_its_projects_a_workspaces_job_never
    assert phases[at - 3:at + 2] == [handler.PHASE_WORKSPACE_PROJECTS, handler.PHASE_PARTICIPANTS,
E   AssertionError: assert ['items', 'fo...ace_projects'] == ['workspace_p...oard_ballots']
E     
E     At index 0 diff: 'items' != 'workspace_projects'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_the_deployments_erasure_by_email_walks_them_after_its_projects_a_workspaces_job_never
============================== 1 failed in 0.38s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_the_deployments_erasure_by_email_walks_them_after_its_projects_a_workspaces_job_never
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **Tests the item.** The deployments erasure by email walks them after its projects a workspaces job never.
- **Real path.** The real retention job (lambda/jobs/retention/saved_links.py and handler.py) against moto's tables, as the erasure by email runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the saved links phase is put before the live links' projects phase instead of after it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.539.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 44 (at 3fe4e1720) as 7.539.00, taken for voc-eval/248 (voc-lead's 17:35 split: 7.539.00's moved test_saved_links.py entries): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
