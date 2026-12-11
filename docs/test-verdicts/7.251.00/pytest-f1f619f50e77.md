---
item: 7.251.00
test: voc-datalake/lambda/shared/test/test_plan_schema_mutation.py::TestLimits::test_the_jobs_cap_counts_every_job_tool_and_comes_after_the_kind_counts
digest: 1d9d81ee227c3f3ae2ab49bdf439d6d56a9f7bc84196688c89a479d9cb870f21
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

The assistant asks for one plan, and one approval, when a request imports a company's reviews, finds its top issue and makes a project with personas, a PR/FAQ and a prototype for it: the one-plan guidance builds a connector per app or page, one run and one wait per kind of source, one choosing step reading each source with list_feedback, then the jobs each with its wait, as many imports and connectors as the caps leave, no PRD (said and offered afterwards), never a connector run as a step of its own; a plan with more than 6 steps that start a background job is refused at proposal in both validators (after the step-kind counts), and the plan catalogue tells the planner so.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_plan_schema_mutation.py::TestLimits::test_the_jobs_cap_counts_every_job_tool_and_comes_after_the_kind_counts
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5341ee683, the carry's base.

## Break

(Python) The job tools are read without merge_documents.

```diff
diff --git a/voc-datalake/lambda/shared/plan_schema.py b/voc-datalake/lambda/shared/plan_schema.py
--- a/voc-datalake/lambda/shared/plan_schema.py
+++ b/voc-datalake/lambda/shared/plan_schema.py
@@ -39,7 +39,7 @@
 NEVER_PREAPPROVABLE_TOOLS: Final[frozenset[str]] = frozenset(CONTRACT['never_preapprovable_tools'])
 CARD_ONLY_WRITE_TOOLS: Final[frozenset[str]] = frozenset(CONTRACT['card_only_write_tools'])
 # The writes that start a background job (schema.ts JOB_TOOLS): at most PLAN_LIMITS['jobs'] in a plan, in its order.
-JOB_TOOLS: Final[tuple[str, ...]] = tuple(CONTRACT['job_tools'])
+JOB_TOOLS: Final[tuple[str, ...]] = tuple(t for t in CONTRACT['job_tools'] if t != 'merge_documents')
 FREE_TEXT_FIELDS: Final[dict[str, list[str]]] = CONTRACT['free_text_fields']
 PACKS: Final[tuple[str, ...]] = tuple(CONTRACT['packs'])
 ADMIN_ONLY_PACKS: Final[frozenset[str]] = frozenset(CONTRACT['admin_only_packs'])
```

## Red

```
E   AssertionError: assert {'run_source'...steps'}], ...} == {'run_source'...steps'}], ...}
E     
E     Differing items:
E     {'generate_personas': [{'message': 'at most 6 steps that start a background job (run_source, run_scraper, run_agent, start_research, generate_personas, generate_document, build_prototype)', 'field': 'steps'}]} != {'generate_personas': [{'message': 'at most 6 steps that start a background job (run_source, run_scraper, run_agent, start_research, generate_personas, generate_document, build_prototype, merge_documents)', 'field': 'steps'}]}
E     {'generate_document': [{'message': 'at most 6 steps that start a background job (run_source, run_scraper, run_agent, star...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_plan_schema_mutation.py::TestLimits::test_the_jobs_cap_counts_every_job_tool_and_comes_after_the_kind_counts
============================== 1 failed in 0.41s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_plan_schema_mutation.py::TestLimits::test_the_jobs_cap_counts_every_job_tool_and_comes_after_the_kind_counts
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

## Reasons

- **Tests the item.** The jobs cap counts every job tool and comes after the kind counts.
- **Real path.** The real validators (`shared/plan_schema.py`, `plan/validate.ts`), the plan catalogue and the guidance builder; nothing of the rule under test mocked.
- **Not a tautology.** The expected refusals, counts and words are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break ((Python) The job tools are read without merge_documents), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/163 on voc-lead's carry of voc-mp-e's bd38244a9 as 7.251.00 (tree 1f9ae2d1, at 5341ee683), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.251.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
