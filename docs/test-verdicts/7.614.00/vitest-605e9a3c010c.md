---
item: 7.614.00
test: voc-datalake/frontend/src/pages/Agents/Registry/RoleModelSetting.test.tsx::Registry: a role's model > says why on a role whose saved pick is Fable while the retention holds it back (7.614.00)
digest: 9dd79bee7d3887996e9b2aea62516974cfaeb8df9d3c607d02e18eb7865aa2d7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Registry/RoleModelSetting.test.tsx -t '^Registry: a role'"'"'s model > says why on a role whose saved pick is Fable while the retention holds it back \(7\.614\.00\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A saved Fable pick gets a greyed twin.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx b/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
--- a/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
@@ -128,7 +128,7 @@
 
 /** (7.614.00) The named picks shown greyed, never picked: Fable while it is held and not the saved pick. */
 function heldPicks(holds: boolean, picks: readonly ModelPick[]): ModelPick[] {
-  return holds && !picks.includes('fable') ? ['fable'] : []
+  return holds ? ['fable'] : [] // voc-eval break
 }
 
 /** The select's options in order, each held one where it sits once enabled: before "Other model…" (else last). */
```

## Red

```
     × says why on a role whose saved pick is Fable while the retention holds it back (7.614.00) 48ms
 Test Files  1 failed (1)
      Tests  1 failed | 22 skipped (23)
 FAIL  src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > says why on a role whose saved pick is Fable while the retention holds it back (7.614.00)
AssertionError: expected [ 'Fable 5.2 (native only)', …(1) ] to have a length of 1 but got 2
- Expected
+ Received
- 1
+ 2
 ❯ src/pages/Agents/Registry/RoleModelSetting.test.tsx:139:84
```

## Green

After `ModelChoiceField.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > says why on a role whose saved pick is Fable while the retention holds it back (7.614.00) 40ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > says why on a role whose saved pick is Fable while the retention holds it back (7.614.00) 75ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > says why on a role whose saved pick is Fable while the retention holds it back (7.614.00) 44ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

## Reasons

- **Tests the item.** Says why on a role whose saved pick is Fable while the retention holds it back (7.614.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a saved Fable pick gets a greyed twin), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
