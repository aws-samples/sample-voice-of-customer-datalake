---
item: 7.237.00
test: voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_every_threaded_persona_and_research_route_has_its_isolation_case
digest: a47574ed940931f7b69fa5d89504d125e6062bac8ddd8f18b335cd3fc1912b9e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 688a5a0a4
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
@@ -510,6 +510,7 @@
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
____ test_every_threaded_persona_and_research_route_has_its_isolation_case _____
<scratch>/voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py:136: in test_every_threaded_persona_and_research_route_has_its_isolation_case
    assert projects_handler.PERSONA_RESEARCH_ROUTES.isdisjoint(projects_handler.NOT_YET)
E   AssertionError: assert False
E    +  where False = <built-in method isdisjoint of frozenset object at 0xe0b0d72b9700>({('POST', '/projects/<project_id>/personas/generate'): '3h-S8', ('POST', '/projects/<project_id>/research'): '3h-S8'})
E    +    where <built-in method isdisjoint of frozenset object at 0xe0b0d72b9700> = frozenset({('POST', '/projects/<project_id>/personas/generate'), ('POST', '/projects/<project_id>/research')}).isdisjoint
E    +      where frozenset({('POST', '/projects/<project_id>/personas/generate'), ('POST', '/projects/<project_id>/research')}) = projects_handler.PERSONA_RESEARCH_ROUTES
E    +    and   {('POST', '/projects/<project_id>/personas/generate'): '3h-S8', ('POST', '/projects/<project_id>/research'): '3h-S8'} = projects_handler.NOT_YET
FAILED <scratch>/voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_every_threaded_persona_and_research_route_has_its_isolation_case
============================== 1 failed in 0.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_every_threaded_persona_and_research_route_has_its_isolation_case
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **Tests the item.** Every threaded persona and research route has its isolation case.
- **Real path.** The real routes (projects_handler's resolver), the real generator (`projects.generate_personas` through its job) and the real research steps, over the moto world of the workspace suites (two workspaces and the deployment, each with its own rows); only Bedrock, the image model and the state machine are the suites' stand-ins.
- **Not a tautology.** The expected keys, rows and answers are the test's literals over its own two workspaces and deployment, not values computed.
- **Fails on the break.** With the break (the persona and research routes are put back under NOT_YET (3h-S8), refused in a workspace again, with one code line after the dict), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.237.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
