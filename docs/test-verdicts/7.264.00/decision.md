---
item: 7.264.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval/178
sha: da51e2753
tree: d76486949a5d8a5f5dcf3e66de7f29e6af74c29d
---

## Reasons

A bug fix: plan_lookup's callers had to guess a looked-up tool's arguments, because plan_catalogue gave only a tool's first sentence; in the Mac's rerun every build case's first find_app_store_app lookup was refused as invalid arguments. The regression test is plan-args.test.ts (red before: no argument names on the line). The rubric part is eval tooling, pinned by errors-recovered.test.ts (red before on the recovered error).

Agreed. A fix of behaviour the deployed chat gets: `tools/server/plan.ts` (the plan catalogue's line and plan_lookup's description) is in the stream bundle, so a caller of plan_lookup now sees each tool's argument names, "?" for an optional one and "none" for none, where before it had to guess and its first lookup was refused. The fix's tests are accepted under this item, each red at its own assertion on its rule's break: the catalogue line without the arguments, an optional one unmarked, a tool with none left blank, and plan_lookup's description not naming them. The rubric's errors_quoted change is eval code (src/evals, which no deployed bundle reaches), pinned by its own tests, each red on its break: an argument error fixed on the next call still asked for; a service error, a refused value, another tool's answer, an earlier answer or a later (not the next) call counted as the fix.
