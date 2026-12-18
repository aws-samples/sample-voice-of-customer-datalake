---
item: 7.606.00
test: voc-datalake/frontend/e2e/tests/erasure-panels-moved.spec.ts::the erasure panels once moved into default > a whole source is erased in default, from acme
digest: e27d53563323c494d94302a220f8a68fe340bdd728e141badeec9f4fdb67b964
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-g
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/erasure-panels-moved.spec.ts -g '(^| )the erasure panels once moved into default a whole source is erased in default, from acme$'
```

## Reasons

1. **The rule it pinned changed, and the test with it: nothing runs under this id.** The owner's answer of 12-18
   ("yes only in the workspace not in default") lets a workspace's admin erase one whole source of that workspace
   alone. So, from acme, the panel is acme's own, and default's whole source is started from inside default.
   voc-mp-d's 7.615.00 (d382c9b20, d7510bee3) split this test in two:
   - "a whole source is erased in default, from default", the old rule where it now applies;
   - "a whole source in acme is acme's own (7.615.00)".
   On 2038bc33e with 7.615.00 applied, `check` says no test has this title.
2. **Neither new title is registered yet.** That's voc-lead's to do: the first under 7.606.00 (the old record's rule,
   which I record on its earlier Break, refitted), the second under 7.615.00.
3. **For voc-lead:** this id is left for `review-change --retire`.
