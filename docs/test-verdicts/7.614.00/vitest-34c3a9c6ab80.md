---
item: 7.614.00
test: voc-datalake/frontend/src/pages/Agents/Registry/RoleModelSetting.test.tsx::Registry: a role's model > shows no greyed Fable once it is enabled, nor on a role on Kiro (7.614.00)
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Registry/RoleModelSetting.test.tsx -t '^Registry: a role'"'"'s model > shows no greyed Fable once it is enabled, nor on a role on Kiro \(7\.614\.00\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A Kiro role shows the greyed Fable.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx b/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
--- a/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
@@ -123,7 +123,7 @@
 /** (7.614.00) Whether this deployment holds Fable back on a native role for the account's Bedrock data retention
  *  (`refused`, the Registry's `bedrock_refused`): then its why is said, whether Fable is greyed or the saved pick. */
 function holdsFable(harness: RunHarness, held: Readonly<Record<string, string>>): boolean {
-  return harness === 'native' && BEDROCK_MODELS.fable in held
+  return BEDROCK_MODELS.fable in held // voc-eval break
 }
 
 /** (7.614.00) The named picks shown greyed, never picked: Fable while it is held and not the saved pick. */
```

## Red

```
     × shows no greyed Fable once it is enabled, nor on a role on Kiro (7.614.00) 57ms
 Test Files  1 failed (1)
      Tests  1 failed | 20 skipped (21)
 FAIL  src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > shows no greyed Fable once it is enabled, nor on a role on Kiro (7.614.00)
AssertionError: expected [ …(10) ] to not include 'Fable 5.2 (native only)'
 ❯ src/pages/Agents/Registry/RoleModelSetting.test.tsx:141:35
```

## Green

After `ModelChoiceField.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > shows no greyed Fable once it is enabled, nor on a role on Kiro (7.614.00) 65ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > shows no greyed Fable once it is enabled, nor on a role on Kiro (7.614.00) 54ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > shows no greyed Fable once it is enabled, nor on a role on Kiro (7.614.00) 54ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

## Reasons

- **Tests the item.** Shows no greyed Fable once it is enabled, nor on a role on Kiro (7.614.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a Kiro role shows the greyed Fable), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
