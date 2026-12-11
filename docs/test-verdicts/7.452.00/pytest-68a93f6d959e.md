---
item: 7.452.00
test: voc-datalake/lambda/jobs/retention/test/test_agent_migration_paused.py::test_the_erasure_takes_the_pauser_off_a_copy_s_migration_paused
digest: 6501acd2d46278940bb12bd89861dde61a94d06b568173f7107ad501eb0f8f6c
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

An erasure by email takes the pauser off a migration copy's migration_paused, the field 7.485.00 named as not reached yet.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_agent_migration_paused.py::test_the_erasure_takes_the_pauser_off_a_copy_s_migration_paused
```

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) In `voc-datalake/lambda/jobs/retention/person_fields.py`, `from shared.agents_store import AGENTS_GSI_PK, AGENTS_INDEX, WORKFLOWS_GSI_PK, agent_key, workflow_current_key; from shared.ws_repo import WorkspaceScope, agents_index_pk; _NESTED: Final = ((_DECISION, ('by_sub', 'by_use` became `from shared.agents_store import (; AGENTS_GSI_PK,; AGENTS_INDEX,; WORKFLOWS_GSI_PK,; agent_key,; listing_pk,; workflow_current_key,; ); from shared.ws_repo import WorkspaceScope; _NESTED: Final = ((_DECISION, ('by_sub', `. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD with voc-mp-j's landing fix staged, tree 605ae714); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/person_fields.py b/voc-datalake/lambda/jobs/retention/person_fields.py
index 246f73259..79768e7d0 100644
--- a/voc-datalake/lambda/jobs/retention/person_fields.py
+++ b/voc-datalake/lambda/jobs/retention/person_fields.py
@@ -158,7 +158,7 @@ _SUB_ONLY: Final = frozenset({('requested_by',)})
 #: pauser, the ``paused_by`` it moved off, kept for 3g3-r to restore with the agent (not built yet).
 _DECISION: Final = 'decision'
 _MIGRATION_PAUSED: Final = 'migration_paused'
-_NESTED: Final = ((_DECISION, ('by_sub', 'by_username')), (_MIGRATION_PAUSED, ('by',)))
+_NESTED: Final = ((_DECISION, ('by_sub', 'by_username')),)  # voc-eval3 break
 #: The paths the views show as a name (the agent's pauser, its history's, a workflow's and a revision's saver, a
 #: decision's maker): set to "Team member" (shared/document_comments.py ``TEAM_MEMBER_NAME``, as the prioritization
 #: setup's editor), so a view never reads a missing name as something else (a revision without a saver is the
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_the_erasure_takes_the_pauser_off_a_copy_s_migration_paused ________
voc-datalake/lambda/jobs/retention/test/test_agent_migration_paused.py:45: in test_the_erasure_takes_the_pauser_off_a_copy_s_migration_paused
    assert row['migration_paused'] == {'at': STAMP, 'by': TEAM_MEMBER}
E   AssertionError: assert {'at': '2026-...'by': 'avery'} == {'at': '2026-...'Team member'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'by': 'avery'} != {'by': 'Team member'}
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_agent_migration_paused.py::test_the_erasure_takes_the_pauser_off_a_copy_s_migration_paused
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

voc-datalake/lambda/jobs/retention/test/test_agent_migration_paused.py . [100%]

============================== 1 passed in 0.54s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_migration_paused.py . [100%]

============================== 1 passed in 0.54s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_migration_paused.py . [100%]

============================== 1 passed in 0.54s ===============================
```

## Reasons

`test_the_erasure_takes_the_pauser_off_a_copy_s_migration_paused`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Judged at the train, beside the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
