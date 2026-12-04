---
item: 7.297.00
test: voc-datalake/lambda/api/test/test_prototype_pins_workspace.py::test_a_members_pin_list_is_their_workspaces_pins_only
digest: 35bd49228021f8ead9ccbe59d2362616de1dc3f4d2b3c3190cd6063c30e0fc84
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: d1d9b550a
tree: 5043985a66c47beb650a4f8e7efbb2b76cb0cada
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_pins_workspace.py::test_a_members_pin_list_is_their_workspaces_pins_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd26f0997, the carry's HEAD (it descends from each item's parent).

## Break

A prototype's pin list is read from the deployment's pin partition, not the request's workspace's.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -5314,7 +5314,7 @@
     status = (app.current_event.query_string_parameters or {}).get('status') or None
     if status is not None and status not in prototype_pins.STATUSES:
         raise ValidationError('status must be open, addressed or resolved')
-    pins = prototype_pins.list_pins(_pins_table(), form_id, status, workspace=_request_scope().workspace)
+    pins = prototype_pins.list_pins(_pins_table(), form_id, status, workspace=None)
     return {'form_id': form_id, 'document_id': document_id, 'count': len(pins), 'pins': pins}
 
 
```

## Red

```
____________ test_a_members_pin_list_is_their_workspaces_pins_only _____________
<scratch>/voc-datalake/lambda/api/test/test_prototype_pins_workspace.py:199: in test_a_members_pin_list_is_their_workspaces_pins_only
    assert [(pin['pin_id'], pin['comment']) for pin in answer['pins']] == [(PIN, 'A pin')]
E   AssertionError: assert [('pin_202611...loyment pin')] == [('pin_202611...23', 'A pin')]
E     
E     At index 0 diff: ('pin_20261127090000000000abc123', 'deployment pin') != ('pin_20261127090000000000abc123', 'A pin')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_prototype_pins_workspace.py::test_a_members_pin_list_is_their_workspaces_pins_only
============================== 1 failed in 0.91s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_prototype_pins_workspace.py::test_a_members_pin_list_is_their_workspaces_pins_only
============================== 1 passed in 1.05s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

## Reasons

- **Tests the item.** A members pin list is their workspaces pins only.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) with the real pin, prototype and document stores over the suite's moto tables and bucket; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows, keys and texts are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (a prototype's pin list is read from the deployment's pin partition, not the request's workspace's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.297.00 (tree 7074298d, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.297.00 (tree 65319a22, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 5043985a at d1d9b550a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
