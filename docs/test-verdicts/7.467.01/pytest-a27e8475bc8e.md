---
item: 7.467.01
test: voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_resume_an_erasure_beat_to_the_lock_says_no_owner_not_busy
digest: fee76b4b8a5dd8f32a945f4ebb75ce743425837d2df5840b13eca02287890edf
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

The heartbeat skips an agent that is on with no owner, named, instead of reading its trigger again every tick; the owner refusals carry codes and say which race they lost (7.462.00's follow-up).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_resume_an_erasure_beat_to_the_lock_says_no_owner_not_busy
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `if not _stored_agent(agent_id).get('owner_sub'):` became `if False:  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 5bde67894..83f81b686 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -485,7 +485,7 @@ def _run_refused(agent_id: str, busy: str) -> ConflictError:
     route read it (an erasure won the race: agents_store.start_run and agent_run_resume hold the lock to an owner),
     else ``busy``, read again strongly consistent (``_stored_agent``: 404 for one archived or gone meanwhile, as
     update_agent answers)."""
-    if not _stored_agent(agent_id).get('owner_sub'):
+    if False:  # voc-eval3 break
         return ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)
     return ConflictError(busy)
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestOwnerFirst.test_a_resume_an_erasure_beat_to_the_lock_says_no_owner_not_busy _
voc-datalake/lambda/api/test/test_agents_owner_codes.py:65: in test_a_resume_an_erasure_beat_to_the_lock_says_no_owner_not_busy
    assert (status, body['code']) == (409, agents_handler.OWNER_FIRST_CODE)
                    ^^^^^^^^^^^^
E   KeyError: 'code'

FAILED voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_resume_an_erasure_beat_to_the_lock_says_no_owner_not_busy
========================= 3 failed, 5 passed in 1.60s ==========================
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

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.66s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.65s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.66s ===============================
```

## Reasons

`test_a_resume_an_erasure_beat_to_the_lock_says_no_owner_not_busy`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
