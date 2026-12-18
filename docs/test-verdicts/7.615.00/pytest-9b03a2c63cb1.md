---
item: 7.615.00
test: voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py::TestTheWorkspaceComesFromTheServer::test_a_whole_source_job_with_no_workspaces_table_fails_and_deletes_nothing
digest: b80e1ef31447f4a87ba07dddcd1b62f0ec67ed2b59d4d3f77031ae019a9fc2d5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py::TestTheWorkspaceComesFromTheServer::test_a_whole_source_job_with_no_workspaces_table_fails_and_deletes_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

A job with no tables to tell default apart let through (my pre-judge's break td382 w6). In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -624,1 +624,1 @@
-            raise ValueError('A whole-source erasure in a workspace needs the tables that tell default apart')
+            return scope
```

## Red

```
_ TestTheWorkspaceComesFromTheServer.test_a_whole_source_job_with_no_workspaces_table_fails_and_deletes_nothing _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py:430: in test_a_whole_source_job_with_no_workspaces_table_fails_and_deletes_nothing
    assert (result['status'], _items(aws), _versions(aws, '')) == ('failed', *before)
E   AssertionError: assert ('completed', set(), []) == ('failed', {(...0b0c0d.json'])
E     
E     At index 0 diff: 'completed' != 'failed'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py::TestTheWorkspaceComesFromTheServer::test_a_whole_source_job_with_no_workspaces_table_fails_and_deletes_nothing
============================== 1 failed in 0.95s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py::TestTheWorkspaceComesFromTheServer::test_a_whole_source_job_with_no_workspaces_table_fails_and_deletes_nothing
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (a job with no tables to tell default apart let through (my pre-judge's break td382 w6)).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
