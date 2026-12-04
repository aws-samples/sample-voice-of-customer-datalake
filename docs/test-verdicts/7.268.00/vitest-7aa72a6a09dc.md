---
item: 7.268.00
test: voc-datalake/frontend/src/pages/Connect/Connect.test.tsx::Connect > keeps the generic failure for the workspace's own 404, even with a project picked: it carries no pin_not_found
digest: 4ec13b1cc179571ee0a6537c6f44a335426f885f28930f0c3adf6abadc090399
verdict: ACCEPT
evaluator: voc-eval/182
author: voc-mp-d/author
sha: e9a8a54db
tree: 468f3c614cf8de25b1dfaae4a31a1420768a5867
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Connect page's mint and the OAuth consent's approval say why a pin was refused, read by the answer's code: a 400 carrying `pin_elsewhere` says the project is not in this workspace and where to make the credential, a 404 carrying `pin_not_found` says the project was not found (the same for a missing one and one out of sight); any other 400 or 404 (the workspace's own among them) keeps the generic failure.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Connect/Connect.test.tsx -t '^Connect > keeps the generic failure for the workspace'"'"'s own 404, even with a project picked: it carries no pin_not_found$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at e9a8a54db, the carry's base.

## Break

Any 404 reads as the pin not found.

```diff
diff --git a/voc-datalake/frontend/src/pages/Connect/pinRefusal.ts b/voc-datalake/frontend/src/pages/Connect/pinRefusal.ts
--- a/voc-datalake/frontend/src/pages/Connect/pinRefusal.ts
+++ b/voc-datalake/frontend/src/pages/Connect/pinRefusal.ts
@@ -22,6 +22,6 @@
 export function pinRefusalOf(error: unknown): PinRefusal | null {
   if (!(error instanceof ApiError)) return null
   if (error.status === 400 && error.code === PIN_ELSEWHERE_CODE) return 'elsewhere'
-  if (error.status === 404 && error.code === PIN_NOT_FOUND_CODE) return 'notFound'
+  if (error.status === 404) return 'notFound'
   return null
 }
```

## Red

```
     × keeps the generic failure for the workspace's own 404, even with a project picked: it carries no pin_not_found 208ms
 Test Files  1 failed (1)
      Tests  1 failed | 22 skipped (23)
 FAIL  src/pages/Connect/Connect.test.tsx > Connect > keeps the generic failure for the workspace's own 404, even with a project picked: it carries no pin_not_found
Error: expect(element).toHaveTextContent()
Expected element to have text content:
Received:
 ❯ expectPinnedMintToSay src/pages/Connect/Connect.test.tsx:169:46
 ❯ src/pages/Connect/Connect.test.tsx:181:5
```

The failure is the test's own expectation, shown above.

## Green

After `pinRefusal.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Connect/Connect.test.tsx > Connect > keeps the generic failure for the workspace's own 404, even with a project picked: it carries no pin_not_found 206ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ src/pages/Connect/Connect.test.tsx > Connect > keeps the generic failure for the workspace's own 404, even with a project picked: it carries no pin_not_found 205ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ src/pages/Connect/Connect.test.tsx > Connect > keeps the generic failure for the workspace's own 404, even with a project picked: it carries no pin_not_found 205ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

## Reasons

- **Tests the item.** Keeps the generic failure for the workspace's own 404, even with a project picked: it carries no pin_not_found.
- **Real path.** The real pages (Connect's MintTokenForm, OAuthConsent) and the shared pinRefusal reader, rendered with the suite's test providers, the server's answer given by the mocked API client as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (any 404 reads as the pin not found), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
