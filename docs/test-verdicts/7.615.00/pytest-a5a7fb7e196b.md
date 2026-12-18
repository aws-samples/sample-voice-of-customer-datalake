---
item: 7.615.00
test: voc-datalake/lambda/api/test/test_agents_engineering_kiro_key.py::test_only_a_deployment_administrator_acting_for_themselves_reaches_the_routes[workspace-admin]
digest: 97095dc1ea31a38398908c5ce3739bb229e9997a108b7fa86be7c89120356c8f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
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

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_agents_engineering_kiro_key.py::test_only_a_deployment_administrator_acting_for_themselves_reaches_the_routes[workspace-admin]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

The engineering gate swapped for any member (my pre-judge's break t7615a-py 18). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_engineering_kiro_routes.py
+++ b/voc-datalake/lambda/shared/agents_engineering_kiro_routes.py
@@ -50,1 +50,1 @@
-    caller = require_engineering_admin(app.current_event.raw_event)
+    caller = type('Anyone', (), {'username': 'anyone', 'subject': 'anyone'})()
```

## Red

```
_ test_only_a_deployment_administrator_acting_for_themselves_reaches_the_routes[workspace-admin] _
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_key.py:154: in test_only_a_deployment_administrator_acting_for_themselves_reaches_the_routes
    assert (answers, _stored(stack), _rows(kiro_key.AUDIT_PK)) == ([403] * 3, [], [])
E   AssertionError: assert ([200, 200, 2...ested', ...}]) == ([403, 403, 403], [], [])
E     
E     At index 0 diff: [200, 200, 200] != [403, 403, 403]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_key.py::test_only_a_deployment_administrator_acting_for_themselves_reaches_the_routes[workspace-admin]
============================== 1 failed in 2.77s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_key.py::test_only_a_deployment_administrator_acting_for_themselves_reaches_the_routes[workspace-admin]
============================== 1 passed in 3.06s ===============================
```

```
============================== 1 passed in 2.75s ===============================
```

```
============================== 1 passed in 2.86s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (the engineering gate swapped for any member (my pre-judge's break t7615a-py 18)).
- **real_path**: it drives the product's own code (agents_engineering_kiro_routes.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
