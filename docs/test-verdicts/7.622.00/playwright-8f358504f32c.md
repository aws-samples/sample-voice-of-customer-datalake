---
item: 7.622.00
test: voc-datalake/frontend/e2e/tests/merge-wizard-states.spec.ts::Remix Documents says the merge it runs > the persona step and the summary list only what is ticked; research keeps none = all
digest: 67a56eba6d93a78f3daf75777efde9f3a5c05cd4699f49d366fb0496c9daad86
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: f0a88d99a
tree: bd386e39de232e8978d80fa21b45f594aab185ef
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The merge wizard says what a merge will read: its summary and its persona step no longer promise every document or persona when none is ticked.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/merge-wizard-states.spec.ts -g '(^| )Remix Documents says the merge it runs the persona step and the summary list only what is ticked; research keeps none = all$'
```

Every run below is this command, on the dev mock of a scratch tree whose files were made equal to the `sha` above, through the repository's own `scripts/mock-e2e.sh`: a fresh mock and Vite each run, this Playwright command from the e2e folder with the mock's ports, `--reporter=line --retries=0` appended (no retry), its switched pass stubbed. The author's tree was not edited.

## Break

The merge wizard's persona step says none ticked means all.

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx b/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx
--- a/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx
@@ -388,7 +388,6 @@
       onContextChange={onContextChange}
       hideDataSources={['feedback']}
       combineDocuments
-      selectedOnly
       renderFinalStep={() => (
         <div className="space-y-6">
           <div>
```

## Red

```
[1/1] [admin] › tests/merge-wizard-states.spec.ts:40:3 › Remix Documents says the merge it runs › the persona step and the summary list only what is ticked; research keeps none = all
  1) [admin] › tests/merge-wizard-states.spec.ts:40:3 › Remix Documents says the merge it runs › the persona step and the summary list only what is ticked; research keeps none = all
    Error: merge-wizard-states: <out>/red/screens/admin-dark-merge-wizard-states.png
    expect(received).toStrictEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: expect(locator).toBeVisible() failed",
    + ]
      60 |       },
      61 |     })
    > 62 |     expect(problems, `merge-wizard-states: ${record.screenshot ?? ''}`).toStrictEqual([])
      63 |   })
      64 | })
      65 |
  1 failed
    [admin] › tests/merge-wizard-states.spec.ts:40:3 › Remix Documents says the merge it runs › the persona step and the summary list only what is ticked; research keeps none = all
```

## Green

After `Wizards.tsx` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/merge-wizard-states.spec.ts:40:3 › Remix Documents says the merge it runs › the persona step and the summary list only what is ticked; research keeps none = all
  1 passed (7.9s)
```

```
[1/1] [admin] › tests/merge-wizard-states.spec.ts:40:3 › Remix Documents says the merge it runs › the persona step and the summary list only what is ticked; research keeps none = all
  1 passed (7.9s)
```

```
[1/1] [admin] › tests/merge-wizard-states.spec.ts:40:3 › Remix Documents says the merge it runs › the persona step and the summary list only what is ticked; research keeps none = all
  1 passed (7.8s)
```

## Reasons

- **Tests the item.** The persona step and the summary list only what is ticked; research keeps none = all.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the merge wizard's persona step says none ticked means all), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.622.00's (voc-mp-d's merge wizard e2e, 12-20 23:38) at f0a88d99a with 7.622.00's tree, on a fresh mock and Vite.
