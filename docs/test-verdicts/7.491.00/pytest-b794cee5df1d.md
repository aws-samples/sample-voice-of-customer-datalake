---
item: 7.491.00
test: voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids
digest: d27ecfa256cf0e4c6df979e6058b3079c9ec24e31c6e8d8fbd22e78c2fe98717
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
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
index f1974b34c..4949198c0 100644
--- a/voc-datalake/lambda/jobs/retention/boards.py
+++ b/voc-datalake/lambda/jobs/retention/boards.py
@@ -265,7 +265,7 @@ def _place(row: Mapping[str, Any]) -> dict[str, str]:
     +1's is keyed by its place, ``tombstone``), and a ``WS#`` key naming no workspace fails here (shared/retention.py
     ``item_scope``)."""
     scope = retention.item_scope(row)
-    return {} if scope is None else {'workspace_id': scope.ws}
+    return {}  # voc-eval break
 
 
 def _put_tombstone_once(aggregates: Any, record: Mapping[str, Any]) -> None:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids _
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py:288: in test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids
    assert {row.get('workspace_id') for row in stones} == {WS}
E   AssertionError: assert {None} == {'ws_01JC3Q8Z...X2Y4A5B6C7D8'}
E     
E     Extra items in the left set:
E     None
E     Extra items in the right set:
E     'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids
============================== 1 failed in 0.50s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]

============================== 1 passed in 0.48s ===============================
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
