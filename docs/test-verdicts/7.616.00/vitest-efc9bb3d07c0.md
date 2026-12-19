---
item: 7.616.00
test: voc-datalake/frontend/src/pages/Agents/RunNowConfirm.test.tsx::RunNowConfirm: the model for this run (7.58.00) > says a Fable pick is not offered where Fable is refused for another reason than the retention (7.616.00)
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/RunNowConfirm.test.tsx -t '^RunNowConfirm: the model for this run \(7\.58\.00\) > says a Fable pick is not offered where Fable is refused for another reason than the retention \(7\.616\.00\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A Fable pick is never said not offered.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx b/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
--- a/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
@@ -130,7 +130,7 @@
 /** (7.616.00) Whether a run's field says `pick` is not offered on its harness: never for a Fable pick while it is held,
  *  which the held note alone says why of (the start stays blocked: useRunModelOffer's blocksStart). */
 function saysNotOffered(pick: ModelPick, harness: RunHarness, enabled: readonly string[] | null, holds: boolean): boolean {
-  return notOffered(pick, harness, enabled) && !(holds && pick === 'fable')
+  return notOffered(pick, harness, enabled) && pick !== 'fable' // voc-eval break
 }
 
 /** (7.616.00) Whether a run's pick (`refuseUnoffered`) is the held Fable: kept, shown greyed, its note the field's alert;
```

## Red

```
     × says a Fable pick is not offered where Fable is refused for another reason than the retention (7.616.00) 5126ms
 Test Files  1 failed (1)
      Tests  1 failed | 21 skipped (22)
 FAIL  src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > says a Fable pick is not offered where Fable is refused for another reason than the retention (7.616.00)
TestingLibraryElementError: Unable to find role="alert"
 ❯ src/pages/Agents/RunNowConfirm.test.tsx:174:25
```

## Green

After `ModelChoiceField.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > says a Fable pick is not offered where Fable is refused for another reason than the retention (7.616.00) 133ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > says a Fable pick is not offered where Fable is refused for another reason than the retention (7.616.00) 151ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > says a Fable pick is not offered where Fable is refused for another reason than the retention (7.616.00) 137ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

## Reasons

- **Tests the item.** Says a Fable pick is not offered where Fable is refused for another reason than the retention (7.616.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a Fable pick is never said not offered), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
