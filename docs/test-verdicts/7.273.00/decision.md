---
item: 7.273.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval/190
sha: da712ce10
tree: 111ffe1a496c36b3dfb93c37d28e1878214e18e2
---

## Reasons

A bug fix: the system prompt (stream bundle) said nothing of a failed read, so a lookup the service failed went unsaid when the plan went ahead. Regression test: read-errors.test.ts (1), red before. The runner change is eval tooling in src/evals, pinned by read-errors.test.ts (2), red before.

Agreed, a fix, and wider than the record says. All three product changes are in the stream bundle and fix what the Mac's 7.269.00 rerun showed:
- the system prompt's new rule: say a read the service failed, quoting it, even when the work goes on;
- plan_catalogue (tools/server/plan.ts): each write's step form now names its pack and kind, the card-only writes the validator always refuses as steps are no longer listed, and one complete import with its source_run wait is shown;
- the guidance (tools/guidance.ts): each import titled for its kind of source, and the agent route's lookups written as plan_lookup calls.

Each is pinned by a regression test, red at its own assertion on its rule's break: (1) the prompt rule removed; (3) the step's pack dropped; (5) the example's wait named `source`; (4) one title for every import; (6) bare lookups. runner.ts's plan_id for an approved plan a case lists nothing for is eval code, pinned by (2), red with it dropped. Five are accepted. (1)'s title says "a read the service failed", which the gate refuses on a passing line, so it needs voc-mp-c's retitle: "…a read the service could not answer…", say.
