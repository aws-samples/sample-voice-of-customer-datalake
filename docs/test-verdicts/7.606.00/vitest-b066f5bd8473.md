---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel once moved > tells a caller who is not one of default's admins so, and reads and sends nothing
digest: 64ec3e3a1ddc6faf3bf9da023700c04f656ed2d477ab4c743635a199bd371fb9
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
@@ -104,1 +104,1 @@
-          <p role="status" className="text-xs text-muted">{t(pending ? 'loadingDefault' : 'notDefaultsAdmin')}</p>
+          <p className="text-xs text-muted">{t(pending ? 'loadingDefault' : 'notDefaultsAdmin')}</p>  // voc-eval break
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (11 tests | 1 failed | 10 skipped) 101ms
   ❯ SourceErasurePanel once moved (5)
     × tells a caller who is not one of default's admins so, and reads and sends nothing 100ms
 Test Files  1 failed (1)
      Tests  1 failed | 10 skipped (11)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > tells a caller who is not one of default's admins so, and reads and sends nothing
Error: expect(element).toHaveAttribute("role", "status") // element.getAttribute("role") === "status"
Expected the element to have attribute:
Received:
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:186:8
    186|       .toHaveAttribute('role', 'status')
    187|     expect(within(region).queryByLabelText('Source')).toBeNull()
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > tells a caller who is not one of default's admins so, and reads and sends nothing 98ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > tells a caller who is not one of default's admins so, and reads and sends nothing 98ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > tells a caller who is not one of default's admins so, and reads and sends nothing 100ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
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
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
