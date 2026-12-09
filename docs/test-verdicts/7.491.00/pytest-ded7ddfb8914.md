---
item: 7.491.00
test: voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_malformed_support_fails_the_job_before_any_row_of_its_page_changes
digest: bcabc525697ff5a248529527c2ec4b81f4b4ec498c45d8714802370084a0894d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 418943abe
tree: f3ee30ba10b1e049c94ba42b1178cd2fe9b64d9b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B4a (voc-mp-g's design, voc-lead.md 21:15; after B2a, 7.455.00): an erasure by email reaches every workspace's feedback boards.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_malformed_support_fails_the_job_before_any_row_of_its_page_changes
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

item_scope swallows the ValueError of a WS# key naming no workspace and reads it as the deployment's: the job completes and the row's reporter is REMOVEd; status 'completed' != 'failed' (A6: also completes, its status assert fails)

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -464,7 +464,10 @@
 def item_scope(item: Mapping[str, Any]) -> WorkspaceScope | None:
     """The workspace ``item`` is stored in (its ``pk``), None for a deployment item; ValueError for a ``WS#`` key
     that names no workspace (never deleted as if it were the deployment's: the run fails and says so)."""
-    return partition_scope(item.get('pk'))
+    try:  # voc-eval break
+        return partition_scope(item.get('pk'))  # voc-eval break
+    except ValueError:  # voc-eval break
+        return None  # voc-eval break
 
 
 def _own_raw_key(item: Mapping[str, Any], bucket: str) -> tuple[str, str] | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py:192: in test_a_malformed_support_fails_the_job_before_any_row_of_its_page_changes
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
FAILED voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_malformed_support_fails_the_job_before_any_row_of_its_page_changes
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `retention.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A malformed support fails the job before any row of its page changes.
- **Real path.** The real retention worker's board erasure (lambda/jobs/retention/boards.py, boards_rekey.py, shared/retention.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (item_scope swallows the ValueError of a WS# key naming no workspace and reads it as the deployment's: the job completes and the row's reporter is REMOVEd; status 'completed' != 'failed' (A6: also completes, its status assert fails)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.491.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
