---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_card_moved_to_a_newer_version_is_closed_on_the_form_it_leaves_in_the_workspace
digest: 959b664ddb13016734d9ab7490586ca1e47f754d8db576568fbf1fbfba38ad58
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Validate step's testers' card is saved in its workspace (3h-S7's card, docs/multi-workspace.md's project plan), and with it the projects API has no route left in NOT_YET: every project route acts…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_card_moved_to_a_newer_version_is_closed_on_the_form_it_leaves_in_the_workspace
```

## Break

`Key=form_key(form_id, workspace=workspace), ConditionExpression='attribute_exists(sk) AND #type = :pin',` made `workspace=None` (the deployment's) in `voc-datalake/lambda/shared/prototype_validation.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_validation.py b/voc-datalake/lambda/shared/prototype_validation.py
--- a/voc-datalake/lambda/shared/prototype_validation.py
+++ b/voc-datalake/lambda/shared/prototype_validation.py
@@ -272,7 +272,7 @@
     stay): the card moved to a newer prototype version, whose testers answer there. A form gone since is left alone."""
     try:
         table.update_item(
-            Key=form_key(form_id, workspace=workspace), ConditionExpression='attribute_exists(sk) AND #type = :pin',
+            Key=form_key(form_id, workspace=None), ConditionExpression='attribute_exists(sk) AND #type = :pin',
             UpdateExpression='SET #open = :closed, #updated_at = :now, #updated_by = :by, '
                              '#write_count = if_not_exists(#write_count, :zero) + :one',
             ExpressionAttributeNames={'#type': 'form_type', '#open': OPEN_FIELD, '#updated_at': 'updated_at',
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py F       [100%]
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:277: in test_a_card_moved_to_a_newer_version_is_closed_on_the_form_it_leaves_in_the_workspace
E   AssertionError: assert True is False
E    +  where True = <built-in method get of dict object at 0xf6ddf49e19c0>('validation_open')
E    +    where <built-in method get of dict object at 0xf6ddf49e19c0> = {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FEEDBACK_FORM', 'sk': 'FORM#pf_4f8090a585b747cb', 'form_id': 'pf_4f8090a585b747cb', 'form_type': 'prototype_pin', ...}.get
E    +    and   'validation_open' = <module 'shared.prototype_validation' from 'voc-datalake/lambda/shared/prototype_validation.py'>.OPEN_FIELD
E    +      where <module 'shared.prototype_validation' from 'voc-datalake/lambda/shared/prototype_validation.py'> = routes.proto
FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_card_moved_to_a_newer_version_is_closed_on_the_form_it_leaves_in_the_workspace
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `prototype_validation.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

## Reasons

The card moves to A's newer version: its own form gets it, the form it leaves (in A's partition) stops offering it, and the deployment's form of the first version's id is left as it was. Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
