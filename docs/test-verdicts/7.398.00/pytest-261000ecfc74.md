---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_card_moved_to_a_newer_version_is_closed_on_the_form_it_leaves_in_the_workspace
digest: 69d1a64a1df686edeccaf7c75f46e67992052e036b78ab3499e3577e741e779b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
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
index d79e90079..e41a37bc3 100644
--- a/voc-datalake/lambda/shared/prototype_validation.py
+++ b/voc-datalake/lambda/shared/prototype_validation.py
@@ -272,7 +272,7 @@ def close_card(table: Any, form_id: str, *, actor_sub: str, workspace: Workspace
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

The test file run on this break; its section, red at its own assertion:

```
_ test_a_card_moved_to_a_newer_version_is_closed_on_the_form_it_leaves_in_the_workspace _
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:277: in test_a_card_moved_to_a_newer_version_is_closed_on_the_form_it_leaves_in_the_workspace
    assert left.get(routes.proto.OPEN_FIELD) is False
E   AssertionError: assert True is False
E    +  where True = <built-in method get of dict object at 0xec6db7b4ca40>('validation_open')
E    +    where <built-in method get of dict object at 0xec6db7b4ca40> = {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FEEDBACK_FORM', 'sk': 'FORM#pf_4f8090a585b747cb', 'form_id': 'pf_4f8090a585b747cb', 'form_type': 'prototype_pin', ...}.get
E    +    and   'validation_open' = <module 'shared.prototype_validation' from '<scratch>/voc-datalake/lambda/shared/prototype_validation.py'>.OPEN_FIELD
E    +      where <module 'shared.prototype_validation' from '<scratch>/voc-datalake/lambda/shared/prototype_validation.py'> = routes.proto

FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_card_moved_to_a_newer_version_is_closed_on_the_form_it_leaves_in_the_workspace
========================= 1 failed, 7 passed in 2.27s ==========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.90s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.87s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.86s ===============================
```

## Reasons

The card moves to A's newer version: its own form gets it, the form it leaves (in A's partition) stops offering it, and the deployment's form of the first version's id is left as it was. Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
