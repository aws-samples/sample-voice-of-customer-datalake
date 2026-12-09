---
item: 7.491.00
test: voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_the_deployments_erasure_reaches_a_workspaces_request_and_support_in_their_own_place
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_the_deployments_erasure_reaches_a_workspaces_request_and_support_in_their_own_place
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

a request's reporter is REMOVEd only for a deployment row: a workspace's request keeps reporter_email/name, the first assert (False, False, title) fails

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards.py b/voc-datalake/lambda/jobs/retention/boards.py
--- a/voc-datalake/lambda/jobs/retention/boards.py
+++ b/voc-datalake/lambda/jobs/retention/boards.py
@@ -367,7 +367,7 @@
     def _erase_row(self, row: Mapping[str, Any]) -> bool:
         own, contact = self.matched(row)
         if not is_support(row):
-            changed = deidentify(self._table, row) if own else False
+            changed = deidentify(self._table, row) if own and retention.item_scope(row) is None else False  # voc-eval break
             # A request naming the address as its contact (7.72.00) loses that field only; its tombstone is the page's.
             return (_remove_request_contact(self._table, row, sorted(self._wanted)) if contact else False) or changed
         # Read first: a +1 removed since the scan gets no tombstone naming an id that is never stored. The tombstone
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py:65: in test_the_deployments_erasure_reaches_a_workspaces_request_and_support_in_their_own_place
E   AssertionError: assert (True, True, 'Split invoices') == (False, False...lit invoices')
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_the_deployments_erasure_reaches_a_workspaces_request_and_support_in_their_own_place
========================= 1 failed, 1 warning in 0.55s =========================
```

## Green

After `boards.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The deployments erasure reaches a workspaces request and support in their own place.
- **Real path.** The real retention worker's board erasure (lambda/jobs/retention/boards.py, boards_rekey.py, shared/retention.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a request's reporter is REMOVEd only for a deployment row: a workspace's request keeps reporter_email/name, the first assert (False, False, title) fails), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.491.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
