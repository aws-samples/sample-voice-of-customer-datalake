---
item: 7.452.00
test: voc-datalake/lambda/jobs/retention/test/test_agent_migration_paused.py::test_the_erasure_takes_the_pauser_off_a_copy_s_migration_paused
digest: cbd2668cda7bb49eab1aaa15de763c71054f35cb828b397bc65e3fe01645a027
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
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

An erasure by email takes the pauser off a migration copy's migration_paused, the field 7.485.00 named as not reached yet.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_agent_migration_paused.py::test_the_erasure_takes_the_pauser_off_a_copy_s_migration_paused
```

## Break

In `voc-datalake/lambda/jobs/retention/person_fields.py`, `from shared.agents_store import AGENTS_GSI_PK, AGENTS_INDEX, WORKFLOWS_GSI_PK, agent_key, workflow_current_key; from shared.ws_repo import WorkspaceScope, agents_index_pk; _NESTED: Final = ((_DECISION, ('by_sub', 'by_use` became `from shared.agents_store import (; AGENTS_GSI_PK,; AGENTS_INDEX,; WORKFLOWS_GSI_PK,; agent_key,; listing_pk,; workflow_current_key,; ); from shared.ws_repo import WorkspaceScope; _NESTED: Final = ((_DECISION, ('by_sub', `. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD with voc-mp-j's landing fix staged, tree 605ae714); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/person_fields.py b/voc-datalake/lambda/jobs/retention/person_fields.py
index 9d06765c7..31bfc1a09 100644
--- a/voc-datalake/lambda/jobs/retention/person_fields.py
+++ b/voc-datalake/lambda/jobs/retention/person_fields.py
@@ -52,14 +52,21 @@ from botocore.exceptions import ClientError
 from jobs.retention import workspaces
 from jobs.retention.engineering_lineage import STORE_AGENTS
 from shared.agent_ids import AGENT_ID_RE, WORKFLOW_ID_RE
-from shared.agents_store import AGENTS_GSI_PK, AGENTS_INDEX, WORKFLOWS_GSI_PK, agent_key, workflow_current_key
+from shared.agents_store import (
+    AGENTS_GSI_PK,
+    AGENTS_INDEX,
+    WORKFLOWS_GSI_PK,
+    agent_key,
+    listing_pk,
+    workflow_current_key,
+)
 from shared.aws import is_conditional_check_failure
 from shared.document_comments import TEAM_MEMBER_NAME
 from shared.ingest_tables import table_view
 from shared.project_walk import checked_key, query_page
 from shared.radar_keys import radar_settings_key, scan_key
 from shared.retention import AGENT_PEOPLE_FIELDS_COUNTER, RADAR_PEOPLE_FIELDS_COUNTER, STORE_RADAR
-from shared.ws_repo import WorkspaceScope, agents_index_pk
+from shared.ws_repo import WorkspaceScope
 
 __all__ = ['agents_start', 'agents_step', 'clear_scope']
 
@@ -111,7 +118,7 @@ _SUB_ONLY: Final = frozenset({('requested_by',)})
 #: pauser, the ``paused_by`` it moved off, kept for 3g3-r to restore with the agent (not built yet).
 _DECISION: Final = 'decision'
 _MIGRATION_PAUSED: Final = 'migration_paused'
-_NESTED: Final = ((_DECISION, ('by_sub', 'by_username')), (_MIGRATION_PAUSED, ('by',)))
+_NESTED: Final = ((_DECISION, ('by_sub', 'by_username')),)  # voc-eval3 break
 #: The paths the views show as a name (the agent's pauser, its history's, a workflow's and a revision's saver, a
 #: decision's maker): set to "Team member" (shared/document_comments.py ``TEAM_MEMBER_NAME``, as the prioritization
 #: setup's editor), so a view never reads a missing name as something else (a revision without a saver is the
@@ -163,7 +170,7 @@ def agents_step(run: dict[str, Any], tables: Mapping[str, Any], scope: Workspace
             return {**part, 'at': following}
         return {**part, 'ids': part['ids'][1:], 'at': None}
     if not part['listed']:
-        rows, following = query_page(view, _listing_partition(listing, scope), part['from'],
+        rows, following = query_page(view, listing_pk(listing, workspace=scope), part['from'],
                                      partition_attribute='gsi1pk', IndexName=AGENTS_INDEX, Limit=AGENTS_PAGE,
                                      ProjectionExpression='#id', ExpressionAttributeNames={'#id': id_field})
         ids = [str(row[id_field]) for row in rows if _LISTINGS[part['listing']][2].fullmatch(str(row.get(id_field)))]
@@ -173,12 +180,6 @@ def agents_step(run: dict[str, Any], tables: Mapping[str, Any], scope: Workspace
     return None
 
 
-def _listing_partition(listing: str, scope: WorkspaceScope | None) -> str:
-    """A scope's gsi1 listing partition: the deployment's ``AGENTS`` / ``WORKFLOWS``, a workspace's
-    ``WS#{ws}#AGENTS`` / ``WS#{ws}#WORKFLOWS`` (shared/ws_repo.py ``agents_index_pk``)."""
-    return listing if scope is None else agents_index_pk(scope, listing)
-
-
 def _projection() -> tuple[str, dict[str, str]]:
     """The partition Query's ``ProjectionExpression`` and its names: the keys, every people field, and of each nested
     map its person keys only (nested paths, so a decision's note is never read)."""
```

## Red

The test file run on this break; its section, red at its own assertion:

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

FAILED voc-datalake/lambda/jobs/retention/test/test_agent_migration_paused.py::test_the_erasure_takes_the_pauser_off_a_copy_s_migration_paused
========================= 1 failed, 1 passed in 0.79s ==========================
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

voc-datalake/lambda/jobs/retention/test/test_agent_migration_paused.py . [100%]

============================== 1 passed in 0.61s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_migration_paused.py . [100%]

============================== 1 passed in 0.61s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_migration_paused.py . [100%]

============================== 1 passed in 0.61s ===============================
```

## Reasons

`test_the_erasure_takes_the_pauser_off_a_copy_s_migration_paused`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Judged at the train, beside the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
