---
item: 7.309.00
test: voc-datalake/frontend/src/workspace/WorkspaceGate.firstRun.test.tsx::a 409 workspace_required outside a workspace > says the caller's workspaces could not be loaded, not that a workspace cannot open, when their list could not be read either
digest: 24ab8d0f24d1531cc50eb746c12bc7f3f46340e84def2782d5cbf17b74d29de3
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: 3a35cad73b128a20ffa7b746ada12ae80d8581e5
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The web app's first run on a deployment born on workspaces (3h-S12a-2b): a caller in no workspace gets the first run, never the app without a workspace; a 409 `workspace_required` on a page the app opened turns the gate to it; and when the caller's list of workspaces could not be read either, the page says that list could not be loaded, never that a workspace cannot open.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspace/WorkspaceGate.firstRun.test.tsx -t '^a 409 workspace_required outside a workspace > says the caller'"'"'s workspaces could not be loaded, not that a workspace cannot open, when their list could not be read either$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run
changes), from the root of my scratch tree at 3a35cad73 (the same code as voc-mp-work's HEAD).

## Break

The gate's decision for a list that could not be read, where a workspace is required, loses its `outside` mark (`withoutList` in `frontend/src/workspace/gateDecision.ts`), so the page tells the caller a workspace cannot open instead of that their workspaces could not be loaded. In my scratch tree; restored and checked byte for byte.

```diff
diff --git a/voc-datalake/frontend/src/workspace/gateDecision.ts b/voc-datalake/frontend/src/workspace/gateDecision.ts
index 28ff1cf4e..95762987a 100644
--- a/voc-datalake/frontend/src/workspace/gateDecision.ts
+++ b/voc-datalake/frontend/src/workspace/gateDecision.ts
@@ -76,7 +76,7 @@ export function gateDecision(
 /** The list could not be read: the app as before only on an address without `/workspace/` where none is required. */
 function withoutList(path: PathWorkspace, required: boolean): GateDecision {
   if (path.kind !== 'none') return { kind: 'unavailable' }
-  return required ? { kind: 'unavailable', outside: true } : { kind: 'without-workspace' }
+  return required ? { kind: 'unavailable' } : { kind: 'without-workspace' }
 }
 
 /**
```

## Red

```
 × src/workspace/WorkspaceGate.firstRun.test.tsx > a 409 workspace_required outside a workspace > says the caller's workspaces could not be loaded, not that a workspace cannot open, when their list could not be read either 5025ms
 Test Files  1 failed (1)
      Tests  1 failed | 10 skipped (11)
 FAIL  src/workspace/WorkspaceGate.firstRun.test.tsx > a 409 workspace_required outside a workspace > says the caller's workspaces could not be loaded, not that a workspace cannot open, when their list could not be read either
TestingLibraryElementError: Unable to find an element with the text: Your workspaces could not be loaded. Try again.. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
```

## Green

Three runs after restoring the file (byte-equal), one at a time.

```
 ✓ src/workspace/WorkspaceGate.firstRun.test.tsx > a 409 workspace_required outside a workspace > says the caller's workspaces could not be loaded, not that a workspace cannot open, when their list could not be read either 45ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/workspace/WorkspaceGate.firstRun.test.tsx > a 409 workspace_required outside a workspace > says the caller's workspaces could not be loaded, not that a workspace cannot open, when their list could not be read either 42ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/workspace/WorkspaceGate.firstRun.test.tsx > a 409 workspace_required outside a workspace > says the caller's workspaces could not be loaded, not that a workspace cannot open, when their list could not be read either 43ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

## Reasons

The web app's real gate (`WorkspaceGate` with its query client, the API answered by the suite's route fake at the fetch edge): the projects request is refused with the 409 `workspace_required` and the caller's list cannot be read (403). It asserts the words a person reads, "Your workspaces could not be loaded. Try again.", that no page opened behind them, and that the 409 really came from the page's own request (the path under test, not a store left set). The expected sentence is the product's copy written out in the test. Red on the break: the outside mark is gone, so the gate shows the not-available page's words instead.
