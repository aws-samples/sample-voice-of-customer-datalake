---
item: 7.297.00
test: voc-datalake/lambda/api/test/test_prototype_pins_workspace.py::test_a_members_reply_lands_on_their_workspaces_pin_only
digest: a4394a3b73ab353eba9e2f6aee7535d1a5ab7fab0b7e124fb2598921ce3f4fc7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: bd21202f1
tree: 3ae5d0e2a8d959c2621b13a0e28d46780a93aae7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A prototype's pins take their workspace (3h-S7, part 1; behind 7.294.00's projects' switch): in a workspace the seven pin routes list, group, reply to and move the workspace's own pins only (a pin only another scope holds cannot be moved there), and with the switch off every pin route acts on the deployment's pins as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_pins_workspace.py::test_a_members_reply_lands_on_their_workspaces_pin_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd26f0997, the carry's HEAD (it descends from each item's parent).

## Break

A reply is appended to the deployment's pin of the same ids, not the workspace's.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_pins.py b/voc-datalake/lambda/shared/prototype_pins.py
--- a/voc-datalake/lambda/shared/prototype_pins.py
+++ b/voc-datalake/lambda/shared/prototype_pins.py
@@ -471,7 +471,7 @@
 def append_reply(table: Any, form_id: str, pin_id: str, reply: dict, *, workspace: WorkspaceScope | None) -> dict:
     """Append ``reply`` to the thread of ``workspace``'s pin (capped); returns the updated pin."""
     response = table.update_item(
-        Key=pin_key(form_id, pin_id, workspace=workspace),
+        Key=pin_key(form_id, pin_id, workspace=None),
         UpdateExpression='SET replies = list_append(if_not_exists(replies, :empty), :reply), updated_at = :now',
         ConditionExpression='attribute_exists(sk) AND (attribute_not_exists(replies) OR size(replies) < :max)',
         ExpressionAttributeValues={':empty': [], ':reply': [reply], ':now': reply['at'], ':max': MAX_REPLIES},
```

## Red

```
___________ test_a_members_reply_lands_on_their_workspaces_pin_only ____________
<scratch>/voc-datalake/lambda/api/test/test_prototype_pins_workspace.py:214: in test_a_members_reply_lands_on_their_workspaces_pin_only
    assert [reply['text'] for reply in world.pin('A')['replies']] == ['Thanks, we will look']
E   AssertionError: assert [] == ['Thanks, we will look']
E     
E     Right contains one more item: 'Thanks, we will look'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_prototype_pins_workspace.py::test_a_members_reply_lands_on_their_workspaces_pin_only
============================== 1 failed in 0.84s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_prototype_pins_workspace.py::test_a_members_reply_lands_on_their_workspaces_pin_only
============================== 1 passed in 0.78s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

## Reasons

- **Tests the item.** A members reply lands on their workspaces pin only.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) with the real pin, prototype and document stores over the suite's moto tables and bucket; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows, keys and texts are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (a reply is appended to the deployment's pin of the same ids, not the workspace's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.297.00 (tree 7074298d, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.297.00 (tree 65319a22, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
