---
item: 7.491.00
test: voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_the_deployments_erasure_reaches_a_workspaces_request_and_support_in_their_own_place
digest: c7fd9603fe87cfd30f54f931a3a7e0d2671289bde7af3fe37522f5f369ead5bf
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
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
@@ -482,7 +482,7 @@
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
_ test_the_deployments_erasure_reaches_a_workspaces_request_and_support_in_their_own_place _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py:68: in test_the_deployments_erasure_reaches_a_workspaces_request_and_support_in_their_own_place
    assert ('reporter_email' in meta, 'reporter_name' in meta, meta['title']) == (False, False, 'Split invoices')
E   AssertionError: assert (True, True, 'Split invoices') == (False, False...lit invoices')
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_the_deployments_erasure_reaches_a_workspaces_request_and_support_in_their_own_place
============================== 1 failed in 0.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_the_deployments_erasure_reaches_a_workspaces_request_and_support_in_their_own_place
============================== 1 passed in 0.47s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

## Reasons

- **Tests the item.** The deployments erasure reaches a workspaces request and support in their own place.
- **Real path.** The real retention worker's board erasure (lambda/jobs/retention/boards.py, boards_rekey.py, shared/retention.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a request's reporter is REMOVEd only for a deployment row: a workspace's request keeps reporter_email/name, the first assert (False, False, title) fails), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.491.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
