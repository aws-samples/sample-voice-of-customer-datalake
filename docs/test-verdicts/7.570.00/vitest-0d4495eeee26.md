---
item: 7.570.00
test: voc-datalake/frontend/src/components/SourcesManager/SourcesManager.moved.test.tsx::MovedSourcePolicies > saves a window without touching the profiles, which are default's
digest: 5b2bcc95f5ba05c1f1fdbec2f0bb017129486e4f39b8bb8882a353eb3ca34a06
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 25bdf7c73
tree: 028bb3d35e3f3f2d2a8644151d8770bffa8e46ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's Sources item (docs/multi-workspace.md (e4), owed before run --apply is lifted), right after slice E.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/SourcesManager.moved.test.tsx -t '^MovedSourcePolicies > saves a window without touching the profiles, which are default'"'"'s$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 25bdf7c73 (the `tree` above), nothing overlaid, recorded at 25bdf7c73.

## Break

The windows' Save also writes the deployment's profiles (an empty PUT /settings/sources), which after the move are default's.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
@@ -59,7 +59,7 @@
     initial: (): DraftProfile[] => toDraft(rows),
     toWire: (next: DraftProfile[]) => windowsOf(toWire(next)),
     problem: (next: DraftProfile[]) => windowsProblem(next),
-    save: (next: RetentionWindow[]) => sourceProfilesApi.saveWindows(next),
+    save: (next: RetentionWindow[]) => { void sourceProfilesApi.saveSourceSettings({ sources: [] }, 'deployment').catch(() => undefined); return sourceProfilesApi.saveWindows(next) }, // voc-eval break
     onSaved: (saved) => queryClient.setQueryData(retentionWindowsKey(), saved),
   })
   const update = (id: string, change: Partial<DraftProfile>) =>
```

## Red

```
     × saves a window without touching the profiles, which are default's 270ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/components/SourcesManager/SourcesManager.moved.test.tsx > MovedSourcePolicies > saves a window without touching the profiles, which are default's
AssertionError: expected [ [ '/settings/sources', …(2) ] ] to strictly equal []
- Expected
+ Received
- []
+ [
+   [
+     "/settings/sources",
+     {
+       "body": "{\"sources\":[]}",
+       "method": "PUT",
+     },
+     "deployment",
+   ],
+ ]
 ❯ src/components/SourcesManager/SourcesManager.moved.test.tsx:48:108
```

The failure is the test's own expectation, shown above.

## Green

After `RetentionWindowsEditor.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/SourcesManager/SourcesManager.moved.test.tsx > MovedSourcePolicies > saves a window without touching the profiles, which are default's 216ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/components/SourcesManager/SourcesManager.moved.test.tsx > MovedSourcePolicies > saves a window without touching the profiles, which are default's 221ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/components/SourcesManager/SourcesManager.moved.test.tsx > MovedSourcePolicies > saves a window without touching the profiles, which are default's 220ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Saves a window without touching the profiles, which are default's.
- **Real path.** The real MovedSourcePolicies, editor and sourceProfilesApi send both requests; fetchApi is the routed stand-in (the sources PUT is unrouted there and rejects, caught).
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the windows' Save also writes the deployment's profiles (an empty PUT /settings/sources), which after the move are default's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
