---
item: 7.272.00
test: voc-datalake/frontend/e2e/tests/assistant-workspace-plan.spec.ts::the owner's request in a workspace that shares the deployment's data > in Acme Outfitters it is the server's sentence and no card
digest: 9cd586d22787a5e322c310594e34dc7b9cdef0aa37855bc8bf9eab9f0fe59f9f
verdict: REJECT
evaluator: voc-eval/189
author: voc-mp-e/author
sha: f1af504ab
tree: 81fb3334cc67c1ac99a4e506a9988c65fb9bf488
checks:
  tests_item: false
  real_path: true
  fails_on_break: false
  not_tautology: true
  stable_3x: false
  runs_in_gate: false
---

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/assistant-workspace-plan.spec.ts -g '(^| )the owner'"'"'s request in a workspace that shares the deployment'"'"'s data in Acme Outfitters it is the server'"'"'s sentence and no card$'
```

## Reasons

1. **The test is no longer in the spec.** voc-mp-e's live amend (after the Mac's live check of 7.272.00 failed: the
   refusal never reached the user) rewrote this case under a new title, "in Acme Outfitters the notice is always shown, and no card holds a refused write". It
   now expects the server's sentence as the stream's own notice, plus a reduced plan's card with no refused write,
   where this one expected no card at all. That is the amend's change of behaviour, by design. The entry names a test
   that no longer exists, so `-g` selects nothing for it: there is nothing for it to test, to fail on a break, or to
   run in the gate.
2. **Its replacement is accepted under this item** (on a frontend break, the answer's text not drawn, and green 3/3
   on a fresh mock each run), with the spec's other case re-recorded.
3. **Why a REJECT and not a replace:** `register --replace` refuses a test that was ever accepted, so this entry leaves
   only through a reviewed `retire` record of a rejected test (docs/feature-tests/README.md). This rejection is that
   path's first step, at voc-lead's request; another session reviews the retire.

No break was run for this verdict: what it rejects is an entry whose test is gone, read against the staged spec.
