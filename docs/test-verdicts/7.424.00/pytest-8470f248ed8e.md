---
item: 7.424.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestWithTheScopeSet::test_the_persons_memory_m2_left_under_default_is_erased
digest: 34dd106cc64511995084911974e6c657e3ea8c8ce8409e1d59585ce31854b7e3
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: a38210c7d30065b31094f17136ad139c8763f80a
tree: 605ae7140e74d9c89ba9cd85af09c48d987d4b60
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, 3g3-c Option A, part 3: the engineering scope's workspace's export carries its engineering rows and lists its objects, an erasure reaches both scopes, and the ha…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestWithTheScopeSet::test_the_persons_memory_m2_left_under_default_is_erased
```

## Break

In `voc-datalake/lambda/jobs/retention/agent_memory.py`, `for scope in erasure_scopes():` became `for scope in erasure_scopes()[-1:]:  # voc-eval3 break: the last scope only`. In my scratch tree at train 23's frozen sha (05fd5383d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/agent_memory.py b/voc-datalake/lambda/jobs/retention/agent_memory.py
index c551c9c4e..0016687f1 100644
--- a/voc-datalake/lambda/jobs/retention/agent_memory.py
+++ b/voc-datalake/lambda/jobs/retention/agent_memory.py
@@ -140,7 +140,7 @@ class AgentMemoryEraser(PersonPhase):
         any scope, else refused (the tombstone only). A step cut short is finished by the next: each erasure reads what
         is left."""
         deleted = 0
-        for scope in erasure_scopes():
+        for scope in erasure_scopes()[-1:]:  # voc-eval3 break: the last scope only
             done = erase_person_rows(self._client, self._table, scope, sub, actor=erasure_actor(self._run),
                                      legal_basis=str(self._run.get('legal_basis') or ''), now=self._clock())
             deleted += done.deleted
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestWithTheScopeSet.test_the_persons_memory_m2_left_under_default_is_erased __
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:126: in test_the_persons_memory_m2_left_under_default_is_erased
    assert _rows(engineering, memory_erasure.person_partition('default', dana)) == []
E   AssertionError: assert [{'pk': 'WS#d...al('1'), ...}] == []
E     
E     Left contains 4 more items, first extra item: {'pk': 'WS#default#AMEM#PERSON#e081c0f6-39fa-4f40-b564-4304ae125ef4', 'sk': 'CONF#amem_91e6f1ea46ce00b5#08996e6909d5cf9a05d5f76f', 'source': 'person:e081c0f6-39fa-4f40-b564-4304ae125ef4', 'comment_url': '', ...}
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestWithTheScopeSet::test_the_persons_memory_m2_left_under_default_is_erased
============================== 1 failed in 0.70s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]

============================== 1 passed in 0.96s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]

============================== 1 passed in 1.71s ===============================
```

## Reasons

With the scope set, an erasure reaches the person's agent memory M2 left under `default` as well as the id's: every scope the walk names. Red on this break at its own assertion (1 red in the run). Real path: the job's own code (the delete sweep, the export, the retention erasure) over moto's tables and buckets, the engineering scope set by the setting as the deployment would set it; nothing of the rule under test mocked but the one injected table answer the outside-row case needs. Not a tautology: the expected rows, objects and scopes are the test's own fixtures (the scope's id, `default`, another workspace), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind ENGINEERING_WORKSPACE (no deployment sets it): pre-judged on voc-mp-l's patch with its CDK cases too (voc-eval3's 18:05 line) and run again here.
- **Re-recorded** by voc-eval3/1: train 27's frozen sha (a38210c7d): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 27's frozen sha (a38210c7d) with voc-mp-j's landing fix staged (tree 605ae714: the retention people-fields policy moved to its own construct, the split CDK tests, person_fields.py's public listing_pk): the entry moved with the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
