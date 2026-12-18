---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_the_flip_finds_no_route_waiting_for_a_slice
digest: fc40792c72aa092a0b4fd02f3f7e83058e93f69cfb72955990197f0f38f361bb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Validate step's testers' card is saved in its workspace (3h-S7's card, docs/multi-workspace.md's project plan), and with it the projects API has no route left in NOT_YET: every project route acts…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_the_flip_finds_no_route_waiting_for_a_slice
```

## Break

A route added to `projects_handler.NOT_YET` as waiting for a slice. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -498,7 +498,7 @@
 #: Every other route of this API, by the 3h slice that moves it (docs/multi-workspace.md, "3h, the switch"). In a
 #: workspace each is refused by name before any project row is read (``_request_scope_of``), never served from the
 #: deployment's rows; the flip (3h-S12) needs this map empty.
-NOT_YET: Final[dict[tuple[str, str], str]] = {
+NOT_YET: Final[dict[tuple[str, str], str]] = {('GET', '/projects/<project_id>/voc-eval3'): '3h-S7',
     # (3h-S3c has left whole: the library, the persona copy and promote, the voice and the Validate step are
     # COMPANY_PERSONA_ROUTES, PERSONA_COPY_ROUTES, VOICE_ROUTES and VALIDATION_ROUTES.)
     # (3h-S7 has left whole: the prototypes' pins (part 1), reads (part 2), drafts, build (BUILD_ROUTES) and the
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py F          [100%]
voc-datalake/lambda/api/test/test_project_routes_workspace.py:656: in test_the_flip_finds_no_route_waiting_for_a_slice
E   AssertionError: assert {('GET', '/pr...l3'): '3h-S7'} == {}
E     
E     Left contains 1 more item:
E     {('GET', '/projects/<project_id>/voc-eval3'): '3h-S7'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_the_flip_finds_no_route_waiting_for_a_slice
========================= 1 failed, 1 warning in 0.61s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

## Reasons

Every project route is threaded since 3h-S7's card (7.398.00), which lifted this test's strict xfail. Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.398.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.398.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.398.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
