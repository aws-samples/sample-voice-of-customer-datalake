---
item: 7.297.00
test: voc-datalake/lambda/api/test/test_prototype_pins_workspace.py::test_a_members_reply_lands_on_their_workspaces_pin_only
digest: 5ad4c70311129c5c9f2eb8b5701be72c92b91257ea512424daaa0eb95ff1fdb9
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
@@ -481,7 +481,7 @@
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
collected 1 item
voc-datalake/lambda/api/test/test_prototype_pins_workspace.py F          [100%]
voc-datalake/lambda/api/test/test_prototype_pins_workspace.py:214: in test_a_members_reply_lands_on_their_workspaces_pin_only
E   AssertionError: assert [] == ['Thanks, we will look']
E     
E     Right contains one more item: 'Thanks, we will look'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_prototype_pins_workspace.py::test_a_members_reply_lands_on_their_workspaces_pin_only
========================= 1 failed, 1 warning in 0.80s =========================
```

## Green

After `prototype_pins.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_pins_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_pins_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_pins_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.74s =========================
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
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.297.00, for its own evaluator (voc-eval3), at our split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.297.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.297.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
