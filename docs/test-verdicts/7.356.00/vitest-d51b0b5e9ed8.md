---
item: 7.356.00
test: voc-datalake/lib/stacks/core-cdn-drafts.test.ts::a workspace's prototype and draft behaviours > serves a workspace's prototype as the deployment's, its CSP function included, and no other folder
digest: 2765f83c8ba56801a94defcc7baf99790a2e336b82fff966f0b91d803929b475
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: f7af9095dcfea897c690ac27b7a7d72b712d6a08
tree: 6ec8e31ed274884e8345cae6bdb1d0e40d8efa92
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's prototypes are served on their own path (3h-S7's serving, of docs/multi-workspace.md's project plan).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-cdn-drafts.test.ts -t '^a workspace'"'"'s prototype and draft behaviours > serves a workspace'"'"'s prototype as the deployment'"'"'s, its CSP function included, and no other folder$'
```

Every run below is this command with `--reporter=verbose` appended: vitest's default reporter prints no line for a
fast passing test when its output is not a terminal, and the verbose one prints each test's line; it changes nothing
of what runs. The red run is the test files' whole run on the break (the same suite, no `-t`).

## Break

The workspace prototypes' CDN behaviour widened to every workspace folder: `WORKSPACE_PROTOTYPE_PATH` `/ws/<id>/prototypes/*` made `/ws/<id>/*` in `lib/stacks/core-cdn.ts`. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/stacks/core-cdn.ts b/voc-datalake/lib/stacks/core-cdn.ts
index 3a2715c48..d4e26d305 100644
--- a/voc-datalake/lib/stacks/core-cdn.ts
+++ b/voc-datalake/lib/stacks/core-cdn.ts
@@ -39,7 +39,7 @@ import { WORKSPACE_ID_PATTERN } from './core-buckets';
  *  `ws/{ws}/prototypes/…` keys one to one (lambda/shared/prototypes.py `_signed_prototype_path`): exactly one
  *  workspace id (`WORKSPACE_ID_PATTERN`, 26 `?`), never `*`, which also matches `/` and would reach a path such as
  *  `/ws/<ws>/raw/prototypes/…` (decision 1, as the grants do). */
-const WORKSPACE_PROTOTYPE_PATH = `/ws/${WORKSPACE_ID_PATTERN}/prototypes/*`;
+const WORKSPACE_PROTOTYPE_PATH = `/ws/${WORKSPACE_ID_PATTERN}/*`;
 const WORKSPACE_PROTOTYPE_DRAFT_PATH = `/ws/${WORKSPACE_ID_PATTERN}/prototypes/*/drafts/*`;
 
 /** The CloudFront path of one workspace id's avatars (3h-S6): `/ws/ws_{26 ?}/avatars/*`, the key pattern itself. */
```

## Red

The test file run on this break (2 ⎯⎯⎯⎯⎯⎯⎯); its failure, at its own expectation:

```
 FAIL  lib/stacks/core-cdn-drafts.test.ts > a workspace's prototype and draft behaviours > serves a workspace's prototype as the deployment's, its CSP function included, and no other folder
Error: no /ws/ws_??????????????????????????/prototypes/* behaviour
 ❯ behaviorAt lib/stacks/core-cdn-drafts.test.ts:32:34
     30| function behaviorAt(pattern: string) {
     31|   const found = behaviors().find((behavior) => behavior.PathPattern ==…
     32|   if (found === undefined) throw new Error(`no ${pattern} behaviour`);
       |                                  ^
     33|   return found;
     34| }
 ❯ lib/stacks/core-cdn-drafts.test.ts:83:19


 Test Files  1 failed (1)
      Tests  2 failed | 3 passed (5)
```

## Green

Three runs of the command above after restoring the file (byte-equal), one at a time (Node 22.23.4 on this machine's
PATH; the engines pin asks for 24, which only the session's shim provides).

```
 ✓ lib/stacks/core-cdn-drafts.test.ts > a workspace's prototype and draft behaviours > serves a workspace's prototype as the deployment's, its CSP function included, and no other folder 1119ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ lib/stacks/core-cdn-drafts.test.ts > a workspace's prototype and draft behaviours > serves a workspace's prototype as the deployment's, its CSP function included, and no other folder 1209ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ lib/stacks/core-cdn-drafts.test.ts > a workspace's prototype and draft behaviours > serves a workspace's prototype as the deployment's, its CSP function included, and no other folder 1174ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

The synthesized stack (or the CloudFront function's code) is read as deployed. Red on this break: the workspace prototypes' CDN behaviour widened to every workspace folder: `WORKSPACE_PROTOTYPE_PATH` `/ws/<id>/prototypes/*` made `/ws/<id>/*` in `lib/stacks/core-cdn.ts`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
