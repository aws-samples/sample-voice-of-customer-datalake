---
item: 7.491.00
test: voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) _place never names the workspace: the contact records carry no workspace_id, {None} != {WS}

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards.py b/voc-datalake/lambda/jobs/retention/boards.py
--- a/voc-datalake/lambda/jobs/retention/boards.py
+++ b/voc-datalake/lambda/jobs/retention/boards.py
@@ -265,7 +265,7 @@
     +1's is keyed by its place, ``tombstone``), and a ``WS#`` key naming no workspace fails here (shared/retention.py
     ``item_scope``)."""
     scope = retention.item_scope(row)
-    return {} if scope is None else {'workspace_id': scope.ws}
+    return {}  # voc-eval break
 
 
 def _put_tombstone_once(aggregates: Any, record: Mapping[str, Any]) -> None:
```

## Red

```
_ test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py:288: in test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids
    assert {row.get('workspace_id') for row in stones} == {WS}
E   AssertionError: assert {None} == {'ws_01JC3Q8Z...X2Y4A5B6C7D8'}
E     
E     Extra items in the left set:
E     None
E     Extra items in the right set:
E     'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **Tests the item.** A workspaces contact only support and request lose the contact and keep their ids.
- **Real path.** The real retention worker's board erasure (lambda/jobs/retention/boards.py, boards_rekey.py, shared/retention.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (_place never names the workspace: the contact records carry no workspace_id, {None} != {WS}), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.491.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test unchanged, its Break refitted (the same changed lines; their context moved). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.491.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.
