---
item: 7.168.00
test: voc-datalake/frontend/src/pages/Settings/Settings.test.tsx::needs attention > counts none from users already read elsewhere either, without the engineering agents
digest: 0405d3dda57fc072538441cacf94342673b6a74532a5821cb8a1d3430b7696a7
verdict: ACCEPT
evaluator: voc-eval/31
author: voc-mp-c/author
sha: 73c55ea39
tree: e03bda3bb9513a61afb6bc378bb37b2fe1f6a6ee
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A fix: Administration's "Needs attention" no longer asks an administrator to set a person's way of working with AI on a deployment where that setting changes nothing. The "no way of working set" item, and its badge on Privacy & access, count only on a deployment that runs the engineering agents (`isEngineeringAvailable`), whether or not the Agents menu shows; the users are read for it only there, and users another page read are not counted without it either.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/Settings.test.tsx -t '^needs attention > counts none from users already read elsewhere either, without the engineering agents$'
```

Every run below is this command, from the root of a scratch tree whose `voc-datalake/frontend/src` was made equal to
the author's staged tree (e03bda3b; nothing unstaged), with the same top-level frontend files (only the version in
package.json and its lock differ). The whole file passed 35 there before the breaks. The author's tree was not edited.
The three green runs add `--reporter=verbose` (the same selection; vitest 5 prints the passing test's own line only
with it when not on a terminal). Recorded at 73c55ea39 (origin, an ancestor of the author's HEAD), as the author asked.

## Break

The count is made whatever the deployment runs (`waysUnset` without its `ways` gate); the read keeps its gate, so only users already in the cache are counted.

```diff
diff --git a/voc-datalake/frontend/src/pages/Settings/useAdminAttention.ts b/voc-datalake/frontend/src/pages/Settings/useAdminAttention.ts
--- a/voc-datalake/frontend/src/pages/Settings/useAdminAttention.ts
+++ b/voc-datalake/frontend/src/pages/Settings/useAdminAttention.ts
@@ -75,7 +75,7 @@
   const connections = useQuery({ queryKey: engineeringConnectionsKeys.list(), queryFn: engineeringConnectionsApi.list, enabled: agents })
   return {
     paused: pausedSources(sources.data),
-    waysUnset: ways ? (users.data?.users ?? []).filter((user) => user.enabled && !readStoredAiMode(user).saved).length : 0,
+    waysUnset: (users.data?.users ?? []).filter((user) => user.enabled && !readStoredAiMode(user).saved).length,
     modelsBlocked: (capacity.data?.models ?? []).filter((row) => isBlockedAccess(row.access?.status ?? 'unknown')).length,
     tokens: agents ? tokensToReplace(connections.data?.connections ?? []).length : 0,
   }
```

The whole gate undone too (`const ways = admin`): red at the same line. This is the break the staged tree before the rework (51261ea4) let through: its one test stayed green with the count's gate alone undone. Each break was restored and compared byte-identical before the next.

## Red

```
     × counts none from users already read elsewhere either, without the engineering agents 28ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 passed | 33 skipped (35)
 FAIL  src/pages/Settings/Settings.test.tsx > needs attention > counts none from users already read elsewhere either, without the engineering agents
AssertionError: expected [ false, true ] to strictly equal [ true, false ]
- Expected
+ Received
 ❯ src/pages/Settings/Settings.test.tsx:234:62
```

The strip counts the cached person again: it says "no way of working set" (the second value), and with two items it no longer reads "1 source paused after errors: Web Scraper" as one line (the first). It fails at the test's first assertion. (This run selected both new tests with `-t '^needs attention > counts no'`; the other stayed green, as its read gate held.)

## Green

After `useAdminAttention.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Settings/Settings.test.tsx > needs attention > counts none from users already read elsewhere either, without the engineering agents 135ms
 Test Files  1 passed (1)
      Tests  1 passed | 34 skipped (35)
```

```
 ✓ src/pages/Settings/Settings.test.tsx > needs attention > counts none from users already read elsewhere either, without the engineering agents 137ms
 Test Files  1 passed (1)
      Tests  1 passed | 34 skipped (35)
```

```
 ✓ src/pages/Settings/Settings.test.tsx > needs attention > counts none from users already read elsewhere either, without the engineering agents 142ms
 Test Files  1 passed (1)
      Tests  1 passed | 34 skipped (35)
```

## Reasons

- **Tests the item.** Users that another page read sit in the shared cache (`usersKey()`, pre-seeded here). On a deployment without the engineering agents, General's strip must still say only what needs attention (the paused source), nothing of a way of working, with no Users link.
- **Real path.** The real Settings page and `useAdminAttention` render in the suite's DOM with a real query client;
  only the API client is mocked at its edge, and the runtime config's `isEngineeringAvailable`, which is the
  deployment's feature flag.
- **Not a tautology.** The texts and names are literals; the strip and the tabs are read from the DOM, and the read is
  observed on the mock.
- **Fails on the break.** With the count made whatever the deployment runs, the strip's assertion fails.
- **Stable.** Green 3/3 after the restore, and the whole file 35 passed before the breaks; no timers or sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
