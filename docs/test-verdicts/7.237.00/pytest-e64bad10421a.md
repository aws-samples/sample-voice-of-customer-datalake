---
item: 7.237.00
test: voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_every_threaded_persona_and_research_route_has_its_isolation_case
digest: 772d793a9999f699e42e28b1982208d000e6e5bc996083e132f0f96aee0ceb11
verdict: ACCEPT
evaluator: voc-eval/145
author: voc-mp-e/author
sha: cf863f02f
tree: 9f0816e9a3b3ec1f07bdce707763b8e956897b28
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Persona generation and research take their workspace (3h-S8, part 5b), with the seam on: the routes start a member's job in their workspace and name it in the work, check and read that workspace's feedback, refuse board requests there; the generator and the research steps read and write that workspace's keys only (the personas, their names to avoid, the replace and its audit, the report, the job status), make no avatars there yet, never read the boards, and ground on the deployment's memories only; NOT_YET is emptied for the slice.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_every_threaded_persona_and_research_route_has_its_isolation_case
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The persona and research routes are put back under NOT_YET (3h-S8), refused in a workspace again, with one code line after the dict.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -456,6 +456,7 @@
     # part 3, the PRD / PR-FAQ, the product report and a decision's Pursue in its part 4, a job's delete, the live
     # count, the persona import, a documents merge, persona generation and research in its part 5.)
 }
+NOT_YET.update(dict.fromkeys(PERSONA_RESEARCH_ROUTES, '3h-S8'))
 #: The reads that resolve fresh anyway: the member picker answers addresses, so a member removed a moment ago in
 #: another container must not list them.
 _FRESH_READS: Final = frozenset({('GET', f'{_P}/members/candidates')})
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py F [100%]
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py:136: in test_every_threaded_persona_and_research_route_has_its_isolation_case
E   AssertionError: assert False
E    +  where False = <built-in method isdisjoint of frozenset object at 0xf65b436742e0>({('GET', '/company-personas'): '3h-S3c', ('POST', '/company-personas/generate'): '3h-S3c', ('POST', '/company-personas/import'): '3h-S3c', ('GET', '/company-personas/jobs'): '3h-S3c', ...})
E    +    where <built-in method isdisjoint of frozenset object at 0xf65b436742e0> = frozenset({('POST', '/projects/<project_id>/personas/generate'), ('POST', '/projects/<project_id>/research')}).isdisjoint
E    +      where frozenset({('POST', '/projects/<project_id>/personas/generate'), ('POST', '/projects/<project_id>/research')}) = projects_handler.PERSONA_RESEARCH_ROUTES
E    +    and   {('GET', '/company-personas'): '3h-S3c', ('POST', '/company-personas/generate'): '3h-S3c', ('POST', '/company-personas/import'): '3h-S3c', ('GET', '/company-personas/jobs'): '3h-S3c', ...} = projects_handler.NOT_YET
FAILED voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_every_threaded_persona_and_research_route_has_its_isolation_case
========================= 1 failed, 1 warning in 0.68s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every threaded persona and research route has its isolation case.
- **Real path.** The real routes (projects_handler's resolver), the real generator (`projects.generate_personas` through its job) and the real research steps, over the moto world of the workspace suites (two workspaces and the deployment, each with its own rows); only Bedrock, the image model and the state machine are the suites' stand-ins.
- **Not a tautology.** The expected keys, rows and answers are the test's literals over its own two workspaces and deployment, not values computed.
- **Fails on the break.** With the break (the persona and research routes are put back under NOT_YET (3h-S8), refused in a workspace again, with one code line after the dict), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f), the first record of this test: the Break, Red and Green above are this run's.
