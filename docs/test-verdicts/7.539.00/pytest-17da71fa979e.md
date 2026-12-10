---
item: 7.539.00
test: voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_the_deployments_erasure_by_email_walks_them_after_its_projects_a_workspaces_job_never
digest: 09d3f800240f0e5b346f2aa8871b37e566623408d893afa369512615a38652b0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e95dcaafd
tree: 4034907de5b3e6d5f5af6726b802980e64e93a5b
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

the saved links phase is put before the live links' projects phase instead of after it

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1263,10 +1263,9 @@
     phases.extend(boards_phase)
     if members.STORE_MEMBERS in walk.tables and members.applies(walk.run):
         phases.append(PHASE_MEMBERS)
+    if saved_links.applies(walk.run, walk.tables):
+        phases.append(PHASE_SAVED_LINKS)  # voc-eval break
     phases.extend(projects_phase)
-    # 7.539.00: default's saved review link rows (saved_links.py), while M3's freeze stands, after the live links
-    if saved_links.applies(walk.run, walk.tables):
-        phases.append(PHASE_SAVED_LINKS)
     # With -c engineeringAgents=true (7.84.00): the agents' memory of the address's person, on the deployment's job and
     # (3g3-c part 4) the engineering scope's own workspace's (agent_memory.py ``applies``).
     if agent_memory.applies(walk.run, walk.tables, bool(USER_POOL_ID)):
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py F            [100%]
voc-datalake/lambda/jobs/retention/test/test_saved_links.py:180: in test_the_deployments_erasure_by_email_walks_them_after_its_projects_a_workspaces_job_never
E   AssertionError: assert 4 == (5 + 1)
E    +  where 4 = <built-in method index of list object at 0xffe7438702c0>('saved_links')
E    +    where <built-in method index of list object at 0xffe7438702c0> = ['registries', 'items', 'form_tests', 'members', 'saved_links', 'workspace_projects', ...].index
E    +    and   'saved_links' = handler.PHASE_SAVED_LINKS
E    +  and   5 = <built-in method index of list object at 0xffe7438702c0>('workspace_projects')
E    +    where <built-in method index of list object at 0xffe7438702c0> = ['registries', 'items', 'form_tests', 'members', 'saved_links', 'workspace_projects', ...].index
E    +    and   'workspace_projects' = handler.PHASE_WORKSPACE_PROJECTS
FAILED voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_the_deployments_erasure_by_email_walks_them_after_its_projects_a_workspaces_job_never
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py .            [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py .            [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py .            [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The deployments erasure by email walks them after its projects a workspaces job never.
- **Real path.** The real retention job (lambda/jobs/retention/saved_links.py and handler.py) against moto's tables, as the erasure by email runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the saved links phase is put before the live links' projects phase instead of after it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.539.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
