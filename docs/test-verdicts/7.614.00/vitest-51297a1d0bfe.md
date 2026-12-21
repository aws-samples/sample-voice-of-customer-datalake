---
item: 7.614.00
test: voc-datalake/frontend/src/pages/Agents/Registry/RoleModelSetting.test.tsx::Registry: a role's model > shows Fable 5.2 greyed on a native role, with why, while the account's data retention holds it back (7.614.00)
digest: 03802dec271cb25ea6f8a994034b8ccfa7fc70842d2757d4e3dbe9c247336511
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Registry/RoleModelSetting.test.tsx -t '^Registry: a role'"'"'s model > shows Fable 5\.2 greyed on a native role, with why, while the account'"'"'s data retention holds it back \(7\.614\.00\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

Fable held back is offered as a normal pick.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx b/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
--- a/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
@@ -230,7 +230,7 @@
           }}>
           {ordered(picks, held).map(({ pick, held: greyed }) => (
             <option key={greyed ? `held-${pick}` : pick || 'default'} value={pick}
-              disabled={greyed || (blocked && pick === 'fable')}>{optionText(pick)}</option>
+              disabled={blocked && pick === 'fable'}>{optionText(pick)}</option>
           ))}
         </select>
         {note !== null && <p id={`${id}-note`} className="text-[12px] text-muted">{note}</p>}
```

## Red

```
     × shows Fable 5.2 greyed on a native role, with why, while the account's data retention holds it back (7.614.00) 36ms
 Test Files  1 failed (1)
      Tests  1 failed | 26 skipped (27)
 FAIL  src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > shows Fable 5.2 greyed on a native role, with why, while the account's data retention holds it back (7.614.00)
AssertionError: expected false to be true // Object.is equality
- Expected
+ Received
- true
+ false
 ❯ src/pages/Agents/Registry/RoleModelSetting.test.tsx:126:29
```

## Green

After `ModelChoiceField.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > shows Fable 5.2 greyed on a native role, with why, while the account's data retention holds it back (7.614.00) 44ms
 Test Files  1 passed (1)
      Tests  1 passed | 26 skipped (27)
```

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > shows Fable 5.2 greyed on a native role, with why, while the account's data retention holds it back (7.614.00) 39ms
 Test Files  1 passed (1)
      Tests  1 passed | 26 skipped (27)
```

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > shows Fable 5.2 greyed on a native role, with why, while the account's data retention holds it back (7.614.00) 39ms
 Test Files  1 passed (1)
      Tests  1 passed | 26 skipped (27)
```

## Reasons

- **Tests the item.** Shows Fable 5.2 greyed on a native role, with why, while the account's data retention holds it back (7.614.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (fable held back is offered as a normal pick), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149 with 7.616.00 in the tree): the train moved this test's digest, and its earlier Break no longer places in today's file (7.616.00's run dialogs widened the option's disabled). The Break is the same rule written against today's code; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
