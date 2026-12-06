---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_the_flip_finds_no_route_waiting_for_a_slice
digest: e07e923dcf73bf155c432a19355fc0433b78a8e0ebb0a4ab4981d19e3adc2851
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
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

a route added to `projects_handler.NOT_YET` as waiting for a slice. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
index d80bfef38..19aa50ad0 100644
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -498,7 +498,7 @@ THREADED_ROUTES: Final = frozenset({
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

The test file run on this break; its section, red at its own assertion:

```
_______________ test_the_flip_finds_no_route_waiting_for_a_slice _______________
voc-datalake/lambda/api/test/test_project_routes_workspace.py:491: in test_the_flip_finds_no_route_waiting_for_a_slice
    assert projects_handler.NOT_YET == {}
E   AssertionError: assert {('GET', '/pr...l3'): '3h-S7'} == {}
E     
E     Left contains 1 more item:
E     {('GET', '/projects/<project_id>/voc-eval3'): '3h-S7'}
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_the_flip_finds_no_route_waiting_for_a_slice
========================= 2 failed, 90 passed in 8.27s =========================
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

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.52s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.50s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]

============================== 1 passed in 0.50s ===============================
```

## Reasons

Every project route is threaded since 3h-S7's card (7.398.00), which lifted this test's strict xfail. Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
