---
item: 7.617.00
test: voc-datalake/lambda/stream/src/assistant/plan/plan-personas.test.ts::withPlanPersonas > a document that sets all_personas itself keeps its own value
digest: cc3a069dd0efc73fb50d9fab7e4cad258e7694346cec754198e3f9f29eb12c1c
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-d
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: 0ee8a7e70cadd35617add4bad94884337840c431
checks:
  tests_item: false
  real_path: false
  fails_on_break: false
  not_tautology: false
  stable_3x: false
  runs_in_gate: false
---

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/plan-personas.test.ts -t '^withPlanPersonas > a document that sets all_personas itself keeps its own value$'
```

## Reasons

1. **The test no longer exists under this id.** On voc-mp-work (243444ff4 with 7.617.00's hand-overs applied, unstaged), voc-mp-d's follow-ups (12-19 21:13) remove it from `plan-personas.test.ts`, so nothing runs under this id and every check is false.
2. **Its rule is now the opposite, by design** (voc-lead's 14:32 ruling 1: `propose_plan` clears an `all_personas` it did not set). A flag the model wrote is dropped before the card. Where the plan's own condition holds, the model's `false` becomes the plan's `true`. Four new tests hold the new rule, registered under 7.617.00 and each recorded on its own break:
   - "the model's flag on an existing project's document is dropped before the card";
   - "the model's flag where no personas step comes first is dropped";
   - "the model's false where the condition holds is the plan's true";
   - "named personas drop a flag beside them: the ids are the selection".
3. **For voc-lead:** this id is left for `review-change --retire` (your 21:14). Its earlier record (voc-eval/248, 12-19) stands as it was.
