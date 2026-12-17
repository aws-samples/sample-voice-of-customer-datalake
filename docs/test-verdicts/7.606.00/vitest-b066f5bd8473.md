---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel once moved > tells a caller who is not one of default's admins so, and reads and sends nothing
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^SourceErasurePanel once moved > tells a caller who is not one of default'"'"'s admins so, and reads and sends nothing$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The not-default's-admin line loses role="status", so a screen reader does not announce it.

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
@@ -107,1 +107,1 @@
-          <p role="status" className="text-xs text-muted">{t(pending ? 'loadingDefault' : 'notDefaultsAdmin')}</p>
+          <p className="text-xs text-muted">{t(pending ? 'loadingDefault' : 'notDefaultsAdmin')}</p>  // voc-eval break
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (20 tests | 1 failed | 19 skipped) 754ms
   ❯ SourceErasurePanel once moved (6)
     × tells a caller who is not one of default's admins so, and reads and sends nothing 745ms
 Test Files  1 failed (1)
      Tests  1 failed | 19 skipped (20)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > tells a caller who is not one of default's admins so, and reads and sends nothing
Error: expect(element).toHaveAttribute("role", "status") // element.getAttribute("role") === "status"
Expected the element to have attribute:
Received:
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:226:8
    226|       .toHaveAttribute('role', 'status')
    227|     expect(within(region).queryByLabelText('Source')).toBeNull()
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > tells a caller who is not one of default's admins so, and reads and sends nothing 582ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > tells a caller who is not one of default's admins so, and reads and sends nothing 744ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > tells a caller who is not one of default's admins so, and reads and sends nothing 683ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

## Reasons

- **Tests the item.** Tells a caller who is not one of default's admins so, and reads and sends nothing.
- **Real path.** An accessibility regression: the line that explains why the form is missing is no longer a status region.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the not-default's-admin line loses role="status", so a screen reader does not announce it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
- **Refitted** by voc-eval2/1 at 4eb4d7caf18563639092f51a545aad77e6f5cd79: the Break above is the earlier one's rule on the code as 7.610.00 left it (the not-default's-admin line loses role="status", the same line now inside 7.610.00's failed-read branch); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
