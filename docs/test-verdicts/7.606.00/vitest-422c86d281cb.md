---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel once moved > reads the deployment's list before the move, as before
digest: e09403b092a2c867c868acd3a94ef37e8802fc08af85c462fffc44a88ab95210
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 1745a8fdfcb99795c833856f5bb036d979acc1d7
tree: 091c182ff00887fee02750d2e6244799a5db9e7d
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
@@ -109,7 +109,7 @@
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
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (20 tests | 1 failed | 19 skipped) 503ms
   ❯ SourceErasurePanel once moved (6)
     × reads the deployment's list before the move, as before 501ms
 Test Files  1 failed (1)
      Tests  1 failed | 19 skipped (20)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > reads the deployment's list before the move, as before
AssertionError: expected <p class="text-xs text-muted"></p> to be null
- Expected:
+ Received:
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:236:93
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > reads the deployment's list before the move, as before 582ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > reads the deployment's list before the move, as before 679ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > reads the deployment's list before the move, as before 609ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

## Reasons

- **Tests the item.** Reads the deployment's list before the move, as before.
- **Real path.** An inverted flag: before the move the admin would be told the erasure goes to default when it actually goes to the deployment.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the note 'this erases the source from the default workspace' is shown when the deployment has not moved, and hidden once it has), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
