---
item: 7.536.00
test: voc-datalake/frontend/src/api/featureRequestsApi.test.ts::the board transport > sends a workspace's public board header, as the token, only to a trusted origin (7.536.00)
digest: 509fe59bbdf82f2e61b9863282043035d9a91f6e8d4d97e797ac30e91794ada4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The feedback boards' follow-ups from 7.514.00 to 7.520.00's reviews (on 7.520.00): a workspace's public board page may make only the calls whose route says it is a public read, and its header never l…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/featureRequestsApi.test.ts -t '^the board transport > sends a workspace'"'"'s public board header, as the token, only to a trusted origin \(7\.536\.00\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to train 39's frozen tip (the `tree` above), recorded at b00a9ee68.

## Break

The board's extra headers go to any origin, not only a trusted one.

```diff
diff --git a/voc-datalake/frontend/src/api/featureRequestsApi.ts b/voc-datalake/frontend/src/api/featureRequestsApi.ts
--- a/voc-datalake/frontend/src/api/featureRequestsApi.ts
+++ b/voc-datalake/frontend/src/api/featureRequestsApi.ts
@@ -172,7 +172,7 @@
   const send = async (url: string, options: RequestInit | undefined, forceRefresh: boolean): Promise<Response> => {
     const trusted = isTrustedOrigin(url)
     const token = trusted ? await getToken(forceRefresh) : null
-    const headers: Record<string, string> = { 'Content-Type': 'application/json', ...workspaceHeader(url), ...(trusted ? extraHeaders : {}) }
+    const headers: Record<string, string> = { 'Content-Type': 'application/json', ...workspaceHeader(url), ...extraHeaders }  // voc-eval break
     if (token !== null && token !== '') headers['Authorization'] = token
     return fetch(url, { ...options, headers })
   }
```

## Red

```
     × sends a workspace's public board header, as the token, only to a trusted origin (7.536.00) 19ms
 Test Files  1 failed (1)
      Tests  1 failed | 12 skipped (13)
 FAIL  src/api/featureRequestsApi.test.ts > the board transport > sends a workspace's public board header, as the token, only to a trusted origin (7.536.00)
AssertionError: expected [ 'northwind-labs', 'northwind-labs' ] to strictly equal [ 'northwind-labs', null ]
- Expected
+ Received
-   null,
+   "northwind-labs",
 ❯ src/api/featureRequestsApi.test.ts:112:69
```

The failure is the test's own expectation, shown above.

## Green

After `featureRequestsApi.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/api/featureRequestsApi.test.ts > the board transport > sends a workspace's public board header, as the token, only to a trusted origin (7.536.00) 14ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
 ✓ src/api/featureRequestsApi.test.ts > the board transport > sends a workspace's public board header, as the token, only to a trusted origin (7.536.00) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
 ✓ src/api/featureRequestsApi.test.ts > the board transport > sends a workspace's public board header, as the token, only to a trusted origin (7.536.00) 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

## Reasons

- **Tests the item.** Sends a workspace's public board header, as the token, only to a trusted origin (7.536.00).
- **Real path.** The real board transport (frontend/src/api/featureRequestsApi.ts `boardTransport`) with fetch and the origin check stubbed at their edges; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the board's extra headers go to any origin, not only a trusted one), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
