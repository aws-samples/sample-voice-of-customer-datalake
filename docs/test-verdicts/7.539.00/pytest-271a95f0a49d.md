---
item: 7.539.00
test: voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_only_the_deployments_erasure_by_email_applies
digest: 0f1c417b2f3f5683e3160ff24931d9ba98e9668c4081a7e74111caa751a735da
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 3fe4e1720
tree: ce6e795515e61a649f60569b83625ee5d3213a41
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_only_the_deployments_erasure_by_email_applies
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

a workspace's own erasure by email is taken for the deployment's

```diff
diff --git a/voc-datalake/lambda/jobs/retention/saved_links.py b/voc-datalake/lambda/jobs/retention/saved_links.py
--- a/voc-datalake/lambda/jobs/retention/saved_links.py
+++ b/voc-datalake/lambda/jobs/retention/saved_links.py
@@ -67,8 +67,7 @@
 def applies(run: Mapping[str, Any], tables: Mapping[str, Any]) -> bool:
     """The deployment's erasure by email (no workspace named, no source), with voc-workspaces and voc-projects (the
     links' rule's) configured."""
-    return (email_without_source(run) and not run.get('workspace_id') and STORE_MEMBERS in tables
-            and 'projects' in tables)
+    return email_without_source(run) and STORE_MEMBERS in tables and 'projects' in tables  # voc-eval break
 
 
 class SavedLinkEraser:
```

## Red

```
______________ test_only_the_deployments_erasure_by_email_applies ______________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py:260: in test_only_the_deployments_erasure_by_email_applies
    assert saved_links.applies({**_run(), 'workspace_id': DEFAULT}, tables) is False
E   AssertionError: assert True is False
E    +  where True = <function applies at 0xfdeb97461d20>({'mode': 'erase', 'run_id': '88ee308406db', 'started_at': '2026-12-10T12:00:00.049802+00:00', 'generation': 0, ...}, {'workspace_members': <object object at 0xfdeb9c72aad0>, 'projects': <object object at 0xfdeb9c72aac0>})
E    +    where <function applies at 0xfdeb97461d20> = saved_links.applies
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_only_the_deployments_erasure_by_email_applies
============================== 1 failed in 0.15s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_only_the_deployments_erasure_by_email_applies
============================== 1 passed in 0.11s ===============================
```

```
============================== 1 passed in 0.11s ===============================
```

```
============================== 1 passed in 0.11s ===============================
```

## Reasons

- **Tests the item.** Only the deployments erasure by email applies.
- **Real path.** The real retention job (lambda/jobs/retention/saved_links.py and handler.py) against moto's tables, as the erasure by email runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a workspace's own erasure by email is taken for the deployment's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.539.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree ce6e7955 at 3fe4e1720 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 44 (at 3fe4e1720) as 7.539.00, taken for voc-eval/248 (voc-lead's 17:35 split: 7.539.00's moved test_saved_links.py entries): a later carry edited this test's file or its chain, which moved its digest.
