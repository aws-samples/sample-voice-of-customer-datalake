---
item: 7.424.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestWithTheScopeSet::test_the_persons_memory_m2_left_under_default_is_erased
digest: e450e685b62bb5fa167e76c37906bd319cd6af460a9fe351326d18d4e504d13c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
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

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/lambda/jobs/retention/agent_memory.py`, `for scope in erasure_scopes():` became `for scope in erasure_scopes()[-1:]:  # voc-eval3 break: the last scope only`. In my scratch tree at train 23's frozen sha (05fd5383d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/agent_memory.py b/voc-datalake/lambda/jobs/retention/agent_memory.py
index f1448e580..b051d5c00 100644
--- a/voc-datalake/lambda/jobs/retention/agent_memory.py
+++ b/voc-datalake/lambda/jobs/retention/agent_memory.py
@@ -157,7 +157,7 @@ class AgentMemoryEraser(PersonPhase):
         whether the deployment's memory held the person is not its admins' to learn). A step cut short is finished by
         the next: each erasure reads what is left."""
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
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:137: in test_the_persons_memory_m2_left_under_default_is_erased
    assert _rows(engineering, memory_erasure.person_partition('default', dana)) == []
E   AssertionError: assert [{'pk': 'WS#d...al('1'), ...}] == []
E     
E     Left contains 4 more items, first extra item: {'pk': 'WS#default#AMEM#PERSON#5de5c19a-7002-4e36-b5f8-41907cd8eb74', 'sk': 'CONF#amem_bb503f8ad20b95b0#baaec9a60ad52441beb53639', 'source': 'person:5de5c19a-7002-4e36-b5f8-41907cd8eb74', 'comment_url': '', ...}
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestWithTheScopeSet::test_the_persons_memory_m2_left_under_default_is_erased
============================== 1 failed in 0.63s ===============================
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

============================== 1 passed in 0.58s ===============================
```

## Reasons

With the scope set, an erasure reaches the person's agent memory M2 left under `default` as well as the id's: every scope the walk names. Red on this break at its own assertion (1 red in the run). Real path: the job's own code (the delete sweep, the export, the retention erasure) over moto's tables and buckets, the engineering scope set by the setting as the deployment would set it; nothing of the rule under test mocked but the one injected table answer the outside-row case needs. Not a tautology: the expected rows, objects and scopes are the test's own fixtures (the scope's id, `default`, another workspace), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind ENGINEERING_WORKSPACE (no deployment sets it): pre-judged on voc-mp-l's patch with its CDK cases too (voc-eval3's 18:05 line) and run again here.
- **Re-recorded** by voc-eval3/1: train 27's frozen sha (a38210c7d): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 27's frozen sha (a38210c7d) with voc-mp-j's landing fix staged (tree 605ae714: the retention people-fields policy moved to its own construct, the split CDK tests, person_fields.py's public listing_pk): the entry moved with the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's landing fix (6e6183324 with voc-lead's 11:22 fixes staged, tree efe02c90); replayed once on that tree, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
