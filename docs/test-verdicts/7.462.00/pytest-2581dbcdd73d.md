---
item: 7.462.00
test: voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::test_the_query_and_the_turn_off_name_only_attributes_the_policy_grants
digest: a614ac3aebd7a5cbd8ea4f1c2ae3e505f45252337c9be3cc2b780ea5e2d0b2ac
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An erasure by email turns off every agent that ran as the person and clears its owner; the administrator who turns such an agent on again becomes its owner, and no run of an ownerless agent starts.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::test_the_query_and_the_turn_off_name_only_attributes_the_policy_grants
```

## Break

In `voc-datalake/lambda/jobs/retention/person_fields.py`, `_OWNER_FIELDS: Final = ('owner_sub', 'owner_username', 'enabled')` became `_OWNER_FIELDS: Final = ('owner_sub', 'owner_username', 'enabled', 'owner_email')  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/person_fields.py b/voc-datalake/lambda/jobs/retention/person_fields.py
index fa9e8ca31..b5e797974 100644
--- a/voc-datalake/lambda/jobs/retention/person_fields.py
+++ b/voc-datalake/lambda/jobs/retention/person_fields.py
@@ -172,7 +172,7 @@
 #: an engineering agent's ``owner_username`` beside it (api/agents_handler.py ``_run_as``; read by
 #: agents/heartbeat/engineering.py and engineering/readiness_aws.py). Not cleared one by one: an agent its owner's
 #: erasure reaches is turned off with them (``_turned_off``); and whether it was on (``enabled``), for the count.
-_OWNER_FIELDS: Final = ('owner_sub', 'owner_username', 'enabled')
+_OWNER_FIELDS: Final = ('owner_sub', 'owner_username', 'enabled', 'owner_email')  # voc-eval3 break
 #: Every path a partition's rows are read for (the projection), beside the keys: of a nested map only the keys that
 #: name a person, never a decision's note.
 _PROJECTED: Final = (*((field,) for field in (*_AGENT_FIELDS, *_OWNER_FIELDS)),
```

## Red

```
____ test_the_query_and_the_turn_off_name_only_attributes_the_policy_grants ____
<scratch>/voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py:287: in test_the_query_and_the_turn_off_name_only_attributes_the_policy_grants
    assert (named('Query') - read, named('UpdateItem') - written) == (set(), set())
E   AssertionError: assert ({'owner_email'}, set()) == (set(), set())
E     
E     At index 0 diff: {'owner_email'} != set()
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::test_the_query_and_the_turn_off_name_only_attributes_the_policy_grants
============================== 1 failed in 0.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::test_the_query_and_the_turn_off_name_only_attributes_the_policy_grants
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

## Reasons

The partition Query names only AGENT_PEOPLE_ATTRIBUTES (its read), the updates only AGENT_PEOPLE_WRITE_ATTRIBUTES; a turn-off is among them. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
