---
item: 7.615.00
test: voc-datalake/lambda/api/test/test_agents_engineering_kiro_key.py::test_removing_deletes_a_key_an_operator_stored_by_hand_before_7_615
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_kiro_key.py::test_removing_deletes_a_key_an_operator_stored_by_hand_before_7_615
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

A key with no state row (stored by hand) is not deleted. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/engineering_kiro_key.py
+++ b/voc-datalake/lambda/shared/engineering_kiro_key.py
@@ -182,1 +182,1 @@
-        ssm.delete_parameter(Name=name)
+        ssm.delete_parameter(Name=name) if last4 else None
```

## Red

```
_____ test_removing_deletes_a_key_an_operator_stored_by_hand_before_7_615 ______
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_key.py:104: in test_removing_deletes_a_key_an_operator_stored_by_hand_before_7_615
    assert (status, body['set'], _stored(stack)) == (200, False, [])
E   AssertionError: assert (200, False, ...cal()), ...}]) == (200, False, [])
E     
E     At index 2 diff: [{'Name': '/test-voc/engineering-kiro/api-key', 'Type': 'SecureString', 'KeyId': 'arn:aws:kms:us-east-1:123456789012:key/22da7d9b-249c-4b44-b372-824da293699a', 'LastModifiedDate': datetime.datetime(2026, 12, 18, 12, 0, 2, 413000, tzinfo=tzlocal()), 'LastModifiedUser': 'N/A', 'Version': 1, 'Tier': 'Standard', 'DataType': 'text'}] != []
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_key.py::test_removing_deletes_a_key_an_operator_stored_by_hand_before_7_615
============================== 1 failed in 3.03s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_kiro_key.py::test_removing_deletes_a_key_an_operator_stored_by_hand_before_7_615
============================== 1 passed in 2.72s ===============================
```

```
============================== 1 passed in 3.01s ===============================
```

```
============================== 1 passed in 2.69s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (a key with no state row (stored by hand) is not deleted).
- **real_path**: it drives the product's own code (engineering_kiro_key.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its tuple gets the parameter still stored.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
