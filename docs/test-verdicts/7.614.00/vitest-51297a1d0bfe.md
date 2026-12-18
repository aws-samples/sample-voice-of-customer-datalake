---
item: 7.614.00
test: voc-datalake/frontend/src/pages/Agents/Registry/RoleModelSetting.test.tsx::Registry: a role's model > shows Fable 5.2 greyed on a native role, with why, while the account's data retention holds it back (7.614.00)
digest: 3b0c17d48d10552cf8799eba8d9bf12369fe50573f1181993faa0e22da26c7b5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 12f9613e8
tree: 8fe7cd1c1358ea4b63c8234135815ab02b17785c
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
@@ -180,7 +180,7 @@
             onChange({ pick, other: pick === 'other' ? draft.other : '' })
           }}>
           {ordered(picks, held).map(({ pick, held: greyed }) => (
-            <option key={greyed ? `held-${pick}` : pick || 'default'} value={pick} disabled={greyed}>{optionText(pick)}</option>
+            <option key={greyed ? `held-${pick}` : pick || 'default'} value={pick}>{optionText(pick)}</option>
           ))}
         </select>
         {note !== null && <p id={`${id}-note`} className="text-[12px] text-muted">{note}</p>}
```

## Red

```
     × shows Fable 5.2 greyed on a native role, with why, while the account's data retention holds it back (7.614.00) 43ms
 Test Files  1 failed (1)
      Tests  1 failed | 20 skipped (21)
 FAIL  src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > shows Fable 5.2 greyed on a native role, with why, while the account's data retention holds it back (7.614.00)
AssertionError: expected false to be true // Object.is equality
- Expected
+ Received
- true
+ false
 ❯ src/pages/Agents/Registry/RoleModelSetting.test.tsx:119:29
```

## Green

After `ModelChoiceField.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > shows Fable 5.2 greyed on a native role, with why, while the account's data retention holds it back (7.614.00) 41ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > shows Fable 5.2 greyed on a native role, with why, while the account's data retention holds it back (7.614.00) 40ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > shows Fable 5.2 greyed on a native role, with why, while the account's data retention holds it back (7.614.00) 39ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

## Reasons

- **Tests the item.** Shows Fable 5.2 greyed on a native role, with why, while the account's data retention holds it back (7.614.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (fable held back is offered as a normal pick), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
