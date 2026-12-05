---
item: 7.237.00
test: voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_every_threaded_persona_and_research_route_has_its_isolation_case
digest: 662b96eb505086378eca49d4a90892607d82a25d5cf5dcc7a19a00b67e6db20b
verdict: ACCEPT
evaluator: voc-eval/228
author: voc-mp-e/author
sha: 1af767042
tree: 447d95b6ca3acc2046d0ba792c4a023ad7938c7a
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
@@ -498,6 +498,7 @@
     # part 3, the PRD / PR-FAQ, the product report and a decision's Pursue in its part 4, a job's delete, the live
     # count, the persona import, a documents merge, persona generation and research in its part 5.)
 }
+NOT_YET.update(dict.fromkeys(PERSONA_RESEARCH_ROUTES, '3h-S8'))
 #: The reads that resolve fresh anyway: the member picker answers addresses, so a member removed a moment ago in
 #: another container must not list them; and the voice offers and a session's state, GETs that write
 #: (shared/voice_sessions.py ``offer`` saves the caller's sessions left without End, ``status`` ends a URL never used
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py F [100%]
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py:136: in test_every_threaded_persona_and_research_route_has_its_isolation_case
E   AssertionError: assert False
E    +  where False = <built-in method isdisjoint of frozenset object at 0xf9e32ae61ee0>({('PUT', '/projects/<project_id>/validation/form'): '3h-S7', ('DELETE', '/projects/<project_id>'): '3h-S4', ('POST', '...ment_id>/drafts'): '3h-S7', ('GET', '/projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>'): '3h-S7', ...})
E    +    where <built-in method isdisjoint of frozenset object at 0xf9e32ae61ee0> = frozenset({('POST', '/projects/<project_id>/personas/generate'), ('POST', '/projects/<project_id>/research')}).isdisjoint
E    +      where frozenset({('POST', '/projects/<project_id>/personas/generate'), ('POST', '/projects/<project_id>/research')}) = projects_handler.PERSONA_RESEARCH_ROUTES
E    +    and   {('PUT', '/projects/<project_id>/validation/form'): '3h-S7', ('DELETE', '/projects/<project_id>'): '3h-S4', ('POST', '...ment_id>/drafts'): '3h-S7', ('GET', '/projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>'): '3h-S7', ...} = projects_handler.NOT_YET
FAILED voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_every_threaded_persona_and_research_route_has_its_isolation_case
========================= 1 failed, 1 warning in 0.65s =========================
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
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.60s =========================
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
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
