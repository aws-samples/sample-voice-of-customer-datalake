---
item: 7.450.00
test: voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestTheDeploymentsErasure::test_it_takes_the_person_off_the_deployments_radar_rows
digest: 8c6a520925e7c3b7b4a0f57f0b6ad4acd9c3714ec89f6dec3c0a1c049ebede21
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

VBF-2 part a: an erasure by email now takes the person off Radar's rows that record who saved or started them, in the deployment's scope and every workspace's, default's copies included.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestTheDeploymentsErasure::test_it_takes_the_person_off_the_deployments_radar_rows
```

## Break

In `voc-datalake/lambda/jobs/retention/person_fields.py`, `from shared.agents_store import AGENTS_GSI_PK, AGENTS_INDEX, WORKFLOWS_GSI_PK, agent_key, workflow_current_key; from shared.ws_repo import WorkspaceScope, agents_index_pk; rows, following = query_page(view, _listing_part` became `from shared.agents_store import (; AGENTS_GSI_PK,; AGENTS_INDEX,; WORKFLOWS_GSI_PK,; agent_key,; listing_pk,; workflow_current_key,; ); from shared.ws_repo import WorkspaceScope; rows, following = query_page(view, listin`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD with voc-mp-j's landing fix staged, tree 605ae714); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/person_fields.py b/voc-datalake/lambda/jobs/retention/person_fields.py
index 9d06765c7..fcd13dafd 100644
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
@@ -196,7 +197,7 @@ def _projection() -> tuple[str, dict[str, str]]:
 
 
 def _names_the_person(value: object, people: Collection[str], usernames: Collection[str]) -> bool:
-    return isinstance(value, str) and bool(value) and (value in people or value in usernames)
+    return isinstance(value, str) and bool(value) and value in usernames  # voc-eval3 break
 
 
 def _matched_paths(row: Mapping[str, Any], people: Collection[str],
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheDeploymentsErasure.test_it_takes_the_person_off_the_deployments_radar_rows _
voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py:90: in test_it_takes_the_person_off_the_deployments_radar_rows
    assert named(aws, None) == NOBODY
E   AssertionError: assert {'config': No...32d4794e18a5'} == {'config': No... 'LAST': None}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'LAST': 'c9f5e74d-765b-4f6c-8cf7-32d4794e18a5'} != {'LAST': None}
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestTheDeploymentsErasure::test_it_takes_the_person_off_the_deployments_radar_rows
========================= 5 failed, 2 passed in 1.71s ==========================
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

voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py .    [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py .    [100%]

============================== 1 passed in 0.50s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py .    [100%]

============================== 1 passed in 0.55s ===============================
```

## Reasons

`test_it_takes_the_person_off_the_deployments_radar_rows`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Judged at the train, beside the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
