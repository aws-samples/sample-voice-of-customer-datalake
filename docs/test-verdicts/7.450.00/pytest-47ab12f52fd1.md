---
item: 7.450.00
test: voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestTheDeploymentsErasure::test_it_takes_the_person_off_the_deployments_radar_rows
digest: b4f05d5d28dc01d45ccf2ed5d2254c6e72be2c2c6a23494a02a5306a12730d3e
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

VBF-2 part a: an erasure by email now takes the person off Radar's rows that record who saved or started them, in the deployment's scope and every workspace's, default's copies included.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestTheDeploymentsErasure::test_it_takes_the_person_off_the_deployments_radar_rows
```

## Break

(Refitted to the code as it is now, the same rule: the break's own line alone; its earlier diff also carried an older landing fix's import and listing hunks, since in the code, so it no longer applied.) In `voc-datalake/lambda/jobs/retention/person_fields.py`, `from shared.agents_store import AGENTS_GSI_PK, AGENTS_INDEX, WORKFLOWS_GSI_PK, agent_key, workflow_current_key; from shared.ws_repo import WorkspaceScope, agents_index_pk; rows, following = query_page(view, _listing_part` became `from shared.agents_store import (; AGENTS_GSI_PK,; AGENTS_INDEX,; WORKFLOWS_GSI_PK,; agent_key,; listing_pk,; workflow_current_key,; ); from shared.ws_repo import WorkspaceScope; rows, following = query_page(view, listin`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD with voc-mp-j's landing fix staged, tree 605ae714); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/person_fields.py b/voc-datalake/lambda/jobs/retention/person_fields.py
index fa9e8ca31..7040935b9 100644
--- a/voc-datalake/lambda/jobs/retention/person_fields.py
+++ b/voc-datalake/lambda/jobs/retention/person_fields.py
@@ -219,7 +219,7 @@ def _projection() -> tuple[str, dict[str, str]]:
 
 
 def _names_the_person(value: object, people: Collection[str], usernames: Collection[str]) -> bool:
-    return isinstance(value, str) and bool(value) and (value in people or value in usernames)
+    return isinstance(value, str) and bool(value) and value in usernames  # voc-eval3 break
 
 
 def _matched_paths(row: Mapping[str, Any], people: Collection[str],
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestTheDeploymentsErasure.test_it_takes_the_person_off_the_deployments_radar_rows _
voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py:90: in test_it_takes_the_person_off_the_deployments_radar_rows
    assert named(aws, None) == NOBODY
E   AssertionError: assert {'config': No...f171766fc690'} == {'config': No... 'LAST': None}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'LAST': 'f89bb057-a72a-443d-94b9-f171766fc690'} != {'LAST': None}
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestTheDeploymentsErasure::test_it_takes_the_person_off_the_deployments_radar_rows
============================== 1 failed in 0.54s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py .    [100%]

============================== 1 passed in 0.52s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py .    [100%]

============================== 1 passed in 0.51s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py .    [100%]

============================== 1 passed in 0.52s ===============================
```

## Reasons

`test_it_takes_the_person_off_the_deployments_radar_rows`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Judged at the train, beside the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
