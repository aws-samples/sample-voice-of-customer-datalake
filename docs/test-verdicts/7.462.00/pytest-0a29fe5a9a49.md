---
item: 7.462.00
test: voc-datalake/lambda/api/test/test_agents_owner_first.py::TestAnEditRacingTheErasure::test_a_write_keeping_the_owner_read_before_it_is_refused[a-null-owner-turning-it-on]
digest: 0c2085c3366f2e50e20ad546f59177aef4a7c0f4455e61633446a42f97e211cd
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_agents_owner_first.py::TestAnEditRacingTheErasure::test_a_write_keeping_the_owner_read_before_it_is_refused[a-null-owner-turning-it-on]'
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `return read.get('owner_sub') or None` became `return store.ANY_OWNER  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 5bde67894..554f8c713 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -462,7 +462,7 @@ def _owner_kept(fields: Mapping[str, Any], read: Mapping[str, Any]) -> object:
     owner = fields.get('owner_sub', read.get('owner_sub'))
     if owner and owner != read.get('owner_sub'):
         return store.ANY_OWNER
-    return read.get('owner_sub') or None
+    return store.ANY_OWNER  # voc-eval3 break
 
 
 def _owner_when_turned_on(fields: Mapping[str, Any], caller: Caller) -> dict[str, str]:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestAnEditRacingTheErasure.test_a_write_keeping_the_owner_read_before_it_is_refused[a-null-owner-turning-it-on] _
voc-datalake/lambda/api/test/test_agents_owner_first.py:193: in test_a_write_keeping_the_owner_read_before_it_is_refused
    assert (status, body.get('error'), stored['enabled'], 'owner_sub' in stored) == (
E   assert (200, None, True, True) == (409, "This a... False, False)
E     
E     At index 0 diff: 200 != 409
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_agents_owner_first.py::TestAnEditRacingTheErasure::test_a_write_keeping_the_owner_read_before_it_is_refused[a-null-owner-turning-it-on]
========================= 5 failed, 12 passed in 2.27s =========================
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

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.66s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.65s ===============================
```

## Reasons

`test_a_write_keeping_the_owner_read_before_it_is_refused`: as its name says. This case: `a-null-owner-turning-it-on`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
