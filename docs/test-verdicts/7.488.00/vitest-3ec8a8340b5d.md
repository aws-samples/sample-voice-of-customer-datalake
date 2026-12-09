---
item: 7.488.00
test: voc-datalake/frontend/src/pages/Settings/RadarExaCard.test.tsx::RadarExaCard > in a workspace, says the key is the workspace's own; outside one, says nothing of it
digest: 57e5eb2812bf53a072ce5714919670cd06163d23f00e7def27b2671a3fcdc897
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 07e3d7e4e
tree: dac327d677bc536736b42a70f0c6da6edd83d7b7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's own Radar Exa key (the owner's decision of 2026-12-08, option B, with A as the stopgap): each
workspace's admins store and remove its own key, only its scans use it, and the migration copies the deployment's key
into `default`'s. Before this release a workspace kept no key (its key routes answered 409) and its scans never used
Exa.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/RadarExaCard.test.tsx -t '^RadarExaCard > in a workspace, says the key is the workspace'"'"'s own; outside one, says nothing of it$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the
root of a scratch tree whose files were made equal to voc-lead's train 32 tree (07e3d7e4e), nothing else unstaged. The
author's tree was not edited.

## Break

The card says the key is the workspace's own outside a workspace too (null counts as one). In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/RadarExaCard.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/RadarExaCard.tsx
@@ -1,1 +1,1 @@
-  const inWorkspace = useCurrentWorkspace() !== null
+  const inWorkspace = useCurrentWorkspace() !== undefined
```

## Red

```
   → expected <p …(1)></p> to be null
 FAIL  src/pages/Settings/RadarExaCard.test.tsx > RadarExaCard > in a workspace, says the key is the workspace's own; outside one, says nothing of it
AssertionError: expected <p …(1)></p> to be null
- Expected:
+ Received:
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/pages/Settings/RadarExaCard.test.tsx > RadarExaCard > in a workspace, says the key is the workspace's own; outside one, says nothing of it 82ms
Test Files  1 passed (1)
Tests  1 passed | 7 skipped (8)
```

```
✓ src/pages/Settings/RadarExaCard.test.tsx > RadarExaCard > in a workspace, says the key is the workspace's own; outside one, says nothing of it 57ms
Test Files  1 passed (1)
Tests  1 passed | 7 skipped (8)
```

```
✓ src/pages/Settings/RadarExaCard.test.tsx > RadarExaCard > in a workspace, says the key is the workspace's own; outside one, says nothing of it 55ms
Test Files  1 passed (1)
Tests  1 passed | 7 skipped (8)
```

## Reasons

- **tests_item**: The scope note shows in a workspace and not outside one.
- **real_path**: the item's own code (`frontend/src/pages/Settings/RadarExaCard.tsx`), rendered by the SPA's own component under its test's stand-ins.
- **fails_on_break**: with the break above, the test is red at its own `expect` (Red).
- **not_tautology**: the expected values are the test's literals, not values the code under test computed.
- **stable_3x**: three green runs, each alone. No clock, network or sleep.
- **runs_in_gate**: an `it` of a `describe` in its suite's vitest files, with no skip.
