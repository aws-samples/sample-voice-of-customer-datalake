---
item: 7.606.00
test: voc-datalake/frontend/src/api/sourceProfilesApi.erasureScope.test.ts::the erasure calls > start one as the deployment, or a whole source in a named workspace, when asked (7.606.00, once moved)
digest: 13b68ac34c6c2bf84f119369cbe1034dfd933d878eed6c96ea1e8d49addfdbbe
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g
sha: 83655e7cd
tree: 177d05f2612069a3c25e6179e7b70aaeb76dba69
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/sourceProfilesApi.erasureScope.test.ts -t '^the erasure calls > start one as the deployment, or a whole source in a named workspace, when asked \(7\.606\.00, once moved\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

StartSourceErasure drops a named workspace ({workspaceId}) and sends the whole-source erasure as the deployment's.

```diff
diff --git a/voc-datalake/frontend/src/api/sourceProfilesApi.ts b/voc-datalake/frontend/src/api/sourceProfilesApi.ts
--- a/voc-datalake/frontend/src/api/sourceProfilesApi.ts
+++ b/voc-datalake/frontend/src/api/sourceProfilesApi.ts
@@ -502,7 +502,7 @@
     scope: HeaderScope = 'deployment'): Promise<ErasureJob | null> =>
     normalizeErasureJob(await fetchApi<unknown>('/settings/erasure', post({
       field: SOURCE_ERASURE_FIELD, value: source, confirm, legal_basis: legalBasis,
-    }), scope)),
+    }), typeof scope === 'string' ? scope : 'deployment')),  // voc-eval break
 
   /** The jobs and the whole-source picker's sources, in `scope`: the current workspace's jobs (no sources) by default;
    *  the deployment's jobs and sources with `'deployment'` (before the move the whole-source panel's; once moved also
```

## Red

```
     × start one as the deployment, or a whole source in a named workspace, when asked (7.606.00, once moved) 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/api/sourceProfilesApi.erasureScope.test.ts > the erasure calls > start one as the deployment, or a whole source in a named workspace, when asked (7.606.00, once moved)
AssertionError: expected [ 'deployment', 'deployment' ] to strictly equal [ 'deployment', …(1) ]
- Expected
+ Received
-   {
-     "workspaceId": "ws_01JCDEFA0000000000000000D1",
-   },
+   "deployment",
 ❯ src/api/sourceProfilesApi.erasureScope.test.ts:30:8
```

## Green

After `sourceProfilesApi.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/api/sourceProfilesApi.erasureScope.test.ts > the erasure calls > start one as the deployment, or a whole source in a named workspace, when asked (7.606.00, once moved) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/api/sourceProfilesApi.erasureScope.test.ts > the erasure calls > start one as the deployment, or a whole source in a named workspace, when asked (7.606.00, once moved) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/api/sourceProfilesApi.erasureScope.test.ts > the erasure calls > start one as the deployment, or a whole source in a named workspace, when asked (7.606.00, once moved) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Start one as the deployment, or a whole source in a named workspace, when asked (7.606.00, once moved).
- **Real path.** A realistic narrowing at the API layer that the moved server refuses (409 moved_into_default), so no whole source could be erased once moved.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (startSourceErasure drops a named workspace ({workspaceId}) and sends the whole-source erasure as the deployment's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
