---
item: 7.616.00
test: voc-datalake/frontend/src/pages/Agents/RunNowConfirm.test.tsx::RunNowConfirm: the model for this run (7.58.00) > says only the held note, as the alert, for a Fable pick made before the listing said it is held, and starts nothing (7.616.00)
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/RunNowConfirm.test.tsx -t '^RunNowConfirm: the model for this run \(7\.58\.00\) > says only the held note, as the alert, for a Fable pick made before the listing said it is held, and starts nothing \(7\.616\.00\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A blocked Fable option stays enabled.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx b/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
--- a/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
@@ -198,7 +198,7 @@
           }}>
           {ordered(picks, held).map(({ pick, held: greyed }) => (
             <option key={greyed ? `held-${pick}` : pick || 'default'} value={pick}
-              disabled={greyed || (blocked && pick === 'fable')}>{optionText(pick)}</option>
+              disabled={greyed}>{optionText(pick)}</option>
           ))}
         </select>
         {note !== null && <p id={`${id}-note`} className="text-[12px] text-muted">{note}</p>}
```

## Red

```
     × says only the held note, as the alert, for a Fable pick made before the listing said it is held, and starts nothing (7.616.00) 161ms
 Test Files  1 failed (1)
      Tests  1 failed | 21 skipped (22)
 FAIL  src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > says only the held note, as the alert, for a Fable pick made before the listing said it is held, and starts nothing (7.616.00)
AssertionError: expected { selected: true, …(3) } to strictly equal { selected: true, …(3) }
- Expected
+ Received
-   "fableDisabled": true,
+   "fableDisabled": false,
 ❯ src/pages/Agents/RunNowConfirm.test.tsx:145:8
```

## Green

After `ModelChoiceField.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > says only the held note, as the alert, for a Fable pick made before the listing said it is held, and starts nothing (7.616.00) 159ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > says only the held note, as the alert, for a Fable pick made before the listing said it is held, and starts nothing (7.616.00) 162ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > says only the held note, as the alert, for a Fable pick made before the listing said it is held, and starts nothing (7.616.00) 166ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

## Reasons

- **Tests the item.** Says only the held note, as the alert, for a Fable pick made before the listing said it is held, and starts nothing (7.616.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a blocked Fable option stays enabled), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
