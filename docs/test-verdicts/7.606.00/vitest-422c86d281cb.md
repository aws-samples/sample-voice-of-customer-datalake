---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel once moved > reads the deployment's list before the move, as before
digest: 6c9ff477d30f87373dbb72b2ca92617132f146eb62fb5ccae7dc184d6a08c285
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g
sha: 5115aaa68
tree: 434fb577fee33b55284e33da1327ae269c78df43
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's (e4) follow-up (TENETS D5): once the deployment has moved into default, Administration's "Delete all data from a source" still sent the erasure as the deployment's, which the server…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^SourceErasurePanel once moved > reads the deployment'"'"'s list before the move, as before$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The note 'this erases the source from the default workspace' is shown when the deployment has not moved, and hidden once it has.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx b/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
@@ -98,7 +98,7 @@
       </ErasureSection>
     )
   }
-  return <SourceErasureForm profiles={profiles} scope={scope} inDefault={moved} />
+  return <SourceErasureForm profiles={profiles} scope={scope} inDefault={!moved} />  // voc-eval break
 }
 
 /**
```

## Red

```
     × reads the deployment's list before the move, as before 106ms
 Test Files  1 failed (1)
      Tests  1 failed | 9 skipped (10)
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > reads the deployment's list before the move, as before
AssertionError: expected <p class="text-xs text-muted"></p> to be null
- Expected:
+ Received:
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:178:93
```

## Green

After `SourceErasurePanel.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > reads the deployment's list before the move, as before 102ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > reads the deployment's list before the move, as before 103ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > reads the deployment's list before the move, as before 102ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

## Reasons

- **Tests the item.** Reads the deployment's list before the move, as before.
- **Real path.** An inverted flag: before the move the admin would be told the erasure goes to default when it actually goes to the deployment.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the note 'this erases the source from the default workspace' is shown when the deployment has not moved, and hidden once it has), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
- **Judged again** by voc-eval/248 on voc-lead's landing fixes at 5115aaa68 (the validate over 7.606.00 to 7.609.00): they edited this test's file (its duplicated setup shared), which moved its digest. The Break is the earlier verdict's own; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
