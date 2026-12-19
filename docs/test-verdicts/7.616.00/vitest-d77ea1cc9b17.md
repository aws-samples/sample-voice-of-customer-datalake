---
item: 7.616.00
test: voc-datalake/frontend/src/pages/Agents/RunNowConfirm.test.tsx::RunNowConfirm: the model for this run (7.58.00) > refuses a GPT 5.6 pick made before the listing said every role runs natively, and starts nothing (7.607.00)
digest: 4de8876040044f5f8beef76a0f4907e0d0b291804d31e1cf496ce327ab516144
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/RunNowConfirm.test.tsx -t '^RunNowConfirm: the model for this run \(7\.58\.00\) > refuses a GPT 5\.6 pick made before the listing said every role runs natively, and starts nothing \(7\.607\.00\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A pick the run's roles do not take no longer blocks Start.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts b/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts
--- a/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts
+++ b/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts
@@ -31,7 +31,7 @@
  *  the data retention is not enabled, so it is refused as any pick not offered, with no need of the held models. */
 export function blocksStart(draft: ModelDraft, offer: Pick<RunModelFieldOffer, 'harness' | 'enabled' | 'check'>): boolean {
   const fableOnKiro = offer.harness === 'kiro' && draft.pick === 'other' && namesFable(draft.other)
-  return modelIssue(draft, offer.check) !== null || notOffered(draft.pick, offer.harness, offer.enabled) || fableOnKiro
+  return modelIssue(draft, offer.check) !== null || fableOnKiro // voc-eval break
 }
 
 /** The listing is read at most once in this long, whichever dialog opens. */
```

## Red

```
     × refuses a GPT 5.6 pick made before the listing said every role runs natively, and starts nothing (7.607.00) 148ms
 Test Files  1 failed (1)
      Tests  1 failed | 21 skipped (22)
 FAIL  src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > refuses a GPT 5.6 pick made before the listing said every role runs natively, and starts nothing (7.607.00)
Error: expect(element).toBeDisabled()
 ❯ src/pages/Agents/RunNowConfirm.test.tsx:127:63
```

## Green

After `useRunModelOffer.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > refuses a GPT 5.6 pick made before the listing said every role runs natively, and starts nothing (7.607.00) 139ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > refuses a GPT 5.6 pick made before the listing said every role runs natively, and starts nothing (7.607.00) 144ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > refuses a GPT 5.6 pick made before the listing said every role runs natively, and starts nothing (7.607.00) 143ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

## Reasons

- **Tests the item.** Refuses a GPT 5.6 pick made before the listing said every role runs natively, and starts nothing (7.607.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a pick the run's roles do not take no longer blocks Start), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
