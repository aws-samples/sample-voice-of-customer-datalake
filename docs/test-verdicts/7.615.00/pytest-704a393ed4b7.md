---
item: 7.615.00
test: voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_a_job_of_a_workspace_m2_names_without_its_slug_fails_and_deletes_nothing
digest: 84130102f20710710bd3f8f8d6d7d6ae11bf7d4aa3cd3a9a836257c3349cea45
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_a_job_of_a_workspace_m2_names_without_its_slug_fails_and_deletes_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

M2's create-default record is not read as default (d382c9b20's w3). In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -646,1 +646,1 @@
-    return guard_default(listing) == ws or is_migrations_default(aggregates, ws)
+    return guard_default(listing) == ws
```

## Red

```
_ test_a_job_of_a_workspace_m2_names_without_its_slug_fails_and_deletes_nothing _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:174: in test_a_job_of_a_workspace_m2_names_without_its_slug_fails_and_deletes_nothing
    _fails_untouched(aws, worker_context, _job(aws, ws=WS_TWO))
<scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:206: in _fails_untouched
    assert (handler.handle_event(event, worker_context)['status'], _items(aws)) == ('failed', kept)
E   AssertionError: assert ('completed',...EDBACK#own')}) == ('failed', {(...ACK#theirs')})
E     
E     At index 0 diff: 'completed' != 'failed'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_a_job_of_a_workspace_m2_names_without_its_slug_fails_and_deletes_nothing
============================== 1 failed in 1.20s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_a_job_of_a_workspace_m2_names_without_its_slug_fails_and_deletes_nothing
============================== 1 passed in 1.22s ===============================
```

```
============================== 1 passed in 1.09s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (m2's create-default record is not read as default (d382c9b20's w3)).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `_fails_untouched`'s assert (the test's whole check, a helper there before 7.615.00) gets the job completed.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
