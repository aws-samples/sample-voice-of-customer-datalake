---
item: 7.624.00
test: voc-datalake/lambda/stream/src/bedrock/model-pick.test.ts::the shared cases (model_pick_cases.json), as Python runs them > reads a fixture that holds cases (an emptied one is red, never a silent pass)
digest: 7511fe1884e3c7b155484e7ac716e63de2eae146ddc8b2a49972eaddade5381b
verdict: REJECT
evaluator: voc-eval2/1
author: voc-mp-e
sha: d66fc1a34e114f0db112ab4bc4d27409d4fd64fd
tree: 25887c961b6240a9060217009c6c052f3427e417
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/bedrock/model-pick.test.ts -t '^the shared cases \(model_pick_cases\.json\), as Python runs them > reads a fixture that holds cases \(an emptied one is red, never a silent pass\)$'
```

## Reasons

1. **No product line decides this case.** It reads `model_pick_cases.json` and asserts the fixture holds cases, so only an emptied or missing fixture can redden it; my pre-judge's 31 product breaks on voc-mp-work's tree (d66fc1a34 with 7.624.00's S2b and voc-mp-d's parts applied, unstaged) reach the shared cases themselves and never this guard, so `real_path` is false.
2. **It is a sound test, of a fixture,** and stays in its file as the shared cases' guard against a silent pass, run by every validate.
3. **For voc-lead:** rejected under your 08:14 ruling (a) (your 10:38: (a) for both), for `review-change --retire` from 7.624.00's registry, with voc-eval as the reviewer.
