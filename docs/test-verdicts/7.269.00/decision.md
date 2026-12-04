---
item: 7.269.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval/183
sha: 73ae01869
tree: c121c738d71adff4bf9911e2b5a8ff0c27d475a7
---

## Reasons

A bug fix: plan_catalogue's lines read like tools of their own (the model called find_app_store_app directly, 'Model called unknown tool') and gave no complete choosing step, so the first propose_plan failed validation in 5 of 6 build cases. plan.ts is in the stream bundle. Regression tests: plan-calls.test.ts (red before). The rest is eval tooling in src/evals, pinned by plan-drafts, plan-running and android-cases tests (red before).

Agreed. A fix of behaviour the deployed chat gets: `tools/server/plan.ts` is in the stream bundle, and plan_catalogue's answer now writes each tool as the call that reaches it (a read as its plan_lookup call, a write as a plan step), says once above the list that a read is reached only through plan_lookup, and shows one complete choosing plan; before, a line read like a tool of its own and the model called it directly, and its first propose_plan failed validation. `tools/client/plan.ts` only names the refusal's existing words (`PLAN_NOT_VALID`, the same text). The four regression tests are accepted, each red at its own assertion: a read's line without plan_lookup, a write's line as a lookup, the reach rule below the list, and the example's choosing step producing no feature_idea. The rest is eval code in src/evals (the rubric's draft and plan-claim rules, package_asked_first, the Android cases, the runner's textsBefore), pinned by its own 13 tests, each red on its break. 7.264.00's three plan-args tests are re-recorded on the new line, each still red on its own break.
