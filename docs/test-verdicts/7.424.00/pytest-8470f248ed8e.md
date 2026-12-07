---
item: 7.424.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestWithTheScopeSet::test_the_persons_memory_m2_left_under_default_is_erased
digest: 9239c8edb61f942838c4ce0202c8012be00f12d52ba2fa8b4f58d273246d6e1f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 05fd5383dc2731e73d97153ea186ddf34350d0f6
tree: 181c6eb72e995746c3e6d1735650c2fca087fb2f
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

The test file run on this break; its section, red at its own assertion:

```
_ TestWithTheScopeSet.test_the_persons_memory_m2_left_under_default_is_erased __
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:126: in test_the_persons_memory_m2_left_under_default_is_erased
    assert _rows(engineering, memory_erasure.person_partition('default', dana)) == []
E   AssertionError: assert [{'pk': 'WS#d...al('1'), ...}] == []
E     
E     Left contains 4 more items, first extra item: {'pk': 'WS#default#AMEM#PERSON#a5c6a562-e263-4dbb-a180-1e23d1523992', 'sk': 'CONF#amem_9cc5d196b894933c#516b83cd1c58b4b01d2a253e', 'source': 'person:a5c6a562-e263-4dbb-a180-1e23d1523992', 'comment_url': '', ...}
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestWithTheScopeSet::test_the_persons_memory_m2_left_under_default_is_erased
======================== 1 failed, 47 passed in 34.29s =========================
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

voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]

============================== 1 passed in 0.58s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]

============================== 1 passed in 0.59s ===============================
```

## Reasons

With the scope set, an erasure reaches the person's agent memory M2 left under `default` as well as the id's: every scope the walk names. Red on this break at its own assertion (1 red in the run). Real path: the job's own code (the delete sweep, the export, the retention erasure) over moto's tables and buckets, the engineering scope set by the setting as the deployment would set it; nothing of the rule under test mocked but the one injected table answer the outside-row case needs. Not a tautology: the expected rows, objects and scopes are the test's own fixtures (the scope's id, `default`, another workspace), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind ENGINEERING_WORKSPACE (no deployment sets it): pre-judged on voc-mp-l's patch with its CDK cases too (voc-eval3's 18:05 line) and run again here.
