---
item: 7.462.00
test: voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::test_the_query_and_the_turn_off_name_only_attributes_the_policy_grants
digest: c4568049af631cb26bc48089c1fe15e9beb5e271fa700faefa9ab8e285959a96
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
@@ -149,7 +149,7 @@ _LABEL_PATHS: Final = frozenset({('paused_by',), ('username',), ('updated_by_use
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

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_the_query_and_the_turn_off_name_only_attributes_the_policy_grants ____
voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py:287: in test_the_query_and_the_turn_off_name_only_attributes_the_policy_grants
    assert (named('Query') - read, named('UpdateItem') - written) == (set(), set())
E   AssertionError: assert ({'owner_email'}, set()) == (set(), set())
E     
E     At index 0 diff: {'owner_email'} != set()
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::test_the_query_and_the_turn_off_name_only_attributes_the_policy_grants
============================== 1 failed in 0.57s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py .    [100%]

============================== 1 passed in 0.53s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py .    [100%]

============================== 1 passed in 0.53s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py .    [100%]

============================== 1 passed in 0.53s ===============================
```

## Reasons

The partition Query names only AGENT_PEOPLE_ATTRIBUTES (its read), the updates only AGENT_PEOPLE_WRITE_ATTRIBUTES; a turn-off is among them. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
