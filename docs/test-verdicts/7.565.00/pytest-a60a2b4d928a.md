---
item: 7.565.00
test: voc-datalake/lambda/api/test/test_project_live_read_messages.py::test_a_link_writers_read_names_the_project
digest: f8d6175e0d3669c762ad6aa74082b1fc76dd1e14ae7d30157c16320c89f890d8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: cb6287604
tree: f454c098db060c7bcb899c33bcfa5c5ec3e11363
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.564.00's two follow-ups: the one change 7.564.00 left out of its own entry, and a test that pins what a failed read of a deployment project's META says.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_live_read_messages.py::test_a_link_writers_read_names_the_project
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 50's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cb6287604.

## Break

The link writers' read no longer names what it checks, so its 500 says the PRD.

```diff
diff --git a/voc-datalake/lambda/shared/engagement_identity.py b/voc-datalake/lambda/shared/engagement_identity.py
--- a/voc-datalake/lambda/shared/engagement_identity.py
+++ b/voc-datalake/lambda/shared/engagement_identity.py
@@ -133,7 +133,7 @@
     table = get_projects_table()
     if table is None:
         raise ConfigurationError('PROJECTS_TABLE not configured')
-    return deployment_project_live(table, project_id, what='the project')
+    return deployment_project_live(table, project_id)
 
 
 def can_view_project(event: Mapping[str, Any], project_id: str, *, workspace: WorkspaceScope | None) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_live_read_messages.py F        [100%]
voc-datalake/lambda/api/test/test_project_live_read_messages.py:40: in test_a_link_writers_read_names_the_project
E   AssertionError: 
E   - Could not check the PRD. Please retry.
E   ?                     ^^^
E   + Could not check the project. Please retry.
E   ?                     ^^^^^^^
FAILED voc-datalake/lambda/api/test/test_project_live_read_messages.py::test_a_link_writers_read_names_the_project
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `engagement_identity.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_live_read_messages.py .        [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_live_read_messages.py .        [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_live_read_messages.py .        [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A link writers read names the project.
- **Real path.** Each test goes through its real caller (agents_handler.py `_require_deployment_prd`, engagement_identity.py `deployment_project_stands`) into shared/project_writes.py `deployment_project_live` and gate_reads; only the projects table (the network edge, made to throttle) and the logger are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the link writers' read no longer names what it checks, so its 500 says the PRD), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 50 as 7.565.00 (at cb6287604, tree f454c098), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-h's aef405090 (as 7.590.00, a working number), on this same break; the Red here is this run's.
