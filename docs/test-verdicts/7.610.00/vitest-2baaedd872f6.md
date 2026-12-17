---
item: 7.610.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel once moved > shows Try again's read running as the access check, its button gone until it answers, one read (7.611.00)
digest: 14d884b9e2cbc0dd1e7256c9eaae029467870adabf62d027fd2ab43fcfe37292
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 387aff953bfeee5fcea87792b36dd4f6cb854d3a
tree: 2bcdc771c35a0abd96996227938679cc687bd7ce
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^SourceErasurePanel once moved > shows Try again'"'"'s read running as the access check, its button gone until it answers, one read \(7\.611\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's ff213300b38bc3b1aa43c2a1db4ecb18276d28fb (tree 443bc53b: 2bd043e0e with voc-mp-g's 7.611.00 follow-ups, which add this test), the gate's own pinned command. The author's tree was not edited.

## Break

The Try again button kept, pressable, beside the access check's status while the read again runs. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
@@ -104,1 +104,1 @@
-          <p role="status" className="text-xs text-muted">{t(pending ? 'loadingDefault' : 'notDefaultsAdmin')}</p>
+          <><p role="status" className="text-xs text-muted">{t(pending ? 'loadingDefault' : 'notDefaultsAdmin')}</p>{pending && <button type="button" onClick={retry} className="btn btn-secondary">{t('retryDefaultAccess')}</button>}</>
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (12 tests | 1 failed | 11 skipped) 134ms
   ❯ SourceErasurePanel once moved (6)
     × shows Try again's read running as the access check, its button gone until it answers, one read (7.611.00) 133ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > shows Try again's read running as the access check, its button gone until it answers, one read (7.611.00)
AssertionError: expected [ 'status', null, …(2) ] to strictly equal [ 'status', null, null, 1 ]
- Expected
+ Received
-   null,
+   <button
+     class="btn btn-secondary"
+     type="button"
+   >
+     Try again
+   </button>,
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:209:28
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > shows Try again's read running as the access check, its button gone until it answers, one read (7.611.00) 128ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > shows Try again's read running as the access check, its button gone until it answers, one read (7.611.00) 125ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > shows Try again's read running as the access check, its button gone until it answers, one read (7.611.00) 123ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **tests_item**: the test pins 7.610.00's Try again on the whole-source panel (voc-lead's 05:03 ruling: that release
  shipped it): while the read again runs, the access check's status is shown, no alert and no button to press again,
  and exactly one read of the caller's workspaces is made; then the form. The break above breaks the second of these.
- **real_path**: it drives the product's own panel (SourceErasurePanel.tsx) and hook (erasureScope.ts, React Query)
  with only the API transport (`fetchApi`) faked by the test; what it asserts is what the panel renders and reads.
  A break calling `retry` twice per click stays green: React Query merges the two refetches into one read, so the
  count pins the reads the server sees, not the handler's calls.
- **fails_on_break**: with the break above it fails at its own assertion: its `toStrictEqual` of the status's role, the alert, the Try again button and the reads made receives the button where `null` is expected. A second break, `retry` reading nothing (erasureScope.ts), turns it red at its own `findByText` of the status, and `pending: false` does the same.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 2bcdc771 at 387aff953bfeee5fcea87792b36dd4f6cb854d3a with voc-mp-g's clone2 patch applied, unstaged (the file's repeated setup shared through two helpers in the file, each test keeping its own assertions; it moved this test's digest): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
