---
item: 7.268.00
test: voc-datalake/frontend/src/pages/OAuthConsent/OAuthConsent.test.tsx::OAuthConsent > says a pinned project lives elsewhere on the 400 that carries pin_elsewhere, read by its code (3h-S9)
digest: 4d9b33f22c716f8ce68aac62e43e5de5216bdac157415c60470dc243bafe601f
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/OAuthConsent/OAuthConsent.test.tsx -t '^OAuthConsent > says a pinned project lives elsewhere on the 400 that carries pin_elsewhere, read by its code \(3h-S9\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at e9a8a54db, the carry's base.

## Break

The consent page shows the generic failure for a refused pin.

```diff
diff --git a/voc-datalake/frontend/src/pages/OAuthConsent/OAuthConsent.tsx b/voc-datalake/frontend/src/pages/OAuthConsent/OAuthConsent.tsx
--- a/voc-datalake/frontend/src/pages/OAuthConsent/OAuthConsent.tsx
+++ b/voc-datalake/frontend/src/pages/OAuthConsent/OAuthConsent.tsx
@@ -37,7 +37,7 @@
 function approveFailure(error: unknown) {
   if (error instanceof ApiError && error.status === 403) return 'oauthConsent.notAMember'
   const refusal = pinRefusalOf(error)
-  return refusal === null ? 'oauthConsent.approveFailed' : PIN_MESSAGE[refusal]
+  return 'oauthConsent.approveFailed'
 }
 
 function ConsentForm({ consent, authorizeQuery }: Readonly<{ consent: Approvable; authorizeQuery: string }>) {
```

## Red

```
     × says a pinned project lives elsewhere on the 400 that carries pin_elsewhere, read by its code (3h-S9) 143ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/pages/OAuthConsent/OAuthConsent.test.tsx > OAuthConsent > says a pinned project lives elsewhere on the 400 that carries pin_elsewhere, read by its code (3h-S9)
Error: expect(element).toHaveTextContent()
Expected element to have text content:
Received:
 ❯ src/pages/OAuthConsent/OAuthConsent.test.tsx:107:46
```

The failure is the test's own expectation, shown above.

## Green

After `OAuthConsent.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/OAuthConsent/OAuthConsent.test.tsx > OAuthConsent > says a pinned project lives elsewhere on the 400 that carries pin_elsewhere, read by its code (3h-S9) 141ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/pages/OAuthConsent/OAuthConsent.test.tsx > OAuthConsent > says a pinned project lives elsewhere on the 400 that carries pin_elsewhere, read by its code (3h-S9) 140ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/pages/OAuthConsent/OAuthConsent.test.tsx > OAuthConsent > says a pinned project lives elsewhere on the 400 that carries pin_elsewhere, read by its code (3h-S9) 139ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Says a pinned project lives elsewhere on the 400 that carries pin_elsewhere, read by its code (3h-S9).
- **Real path.** The real pages (Connect's MintTokenForm, OAuthConsent) and the shared pinRefusal reader, rendered with the suite's test providers, the server's answer given by the mocked API client as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the consent page shows the generic failure for a refused pin), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
