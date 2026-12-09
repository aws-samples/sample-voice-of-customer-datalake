---
item: 7.491.00
test: voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

_place never names the workspace: the contact records carry no workspace_id, {None} != {WS}

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards.py b/voc-datalake/lambda/jobs/retention/boards.py
--- a/voc-datalake/lambda/jobs/retention/boards.py
+++ b/voc-datalake/lambda/jobs/retention/boards.py
@@ -188,7 +188,7 @@
     the deployment's (the lineage pass reads a board request's tombstone by its id alone, lineage.py), and a
     ``WS#`` key naming no workspace fails here (shared/retention.py ``item_scope``)."""
     scope = retention.item_scope(row)
-    return {} if scope is None else {'workspace_id': scope.ws}
+    return {}  # voc-eval break
 
 
 def tombstone(run: Mapping[str, Any], row: Mapping[str, Any], now: str,
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py:133: in test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids
E   AssertionError: assert {None} == {'ws_01JC3Q8Z...X2Y4A5B6C7D8'}
E     
E     Extra items in the left set:
E     None
E     Extra items in the right set:
E     'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `boards.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces contact only support and request lose the contact and keep their ids.
- **Real path.** The real retention worker's board erasure (lambda/jobs/retention/boards.py, boards_rekey.py, shared/retention.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (_place never names the workspace: the contact records carry no workspace_id, {None} != {WS}), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.491.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
