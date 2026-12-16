---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel once moved > lists default's sources and jobs, says so, and sends the erasure to default from another workspace
digest: c93359996f2025136bc3d99e13fdfac32bf87835f677d8413a47d9172dc3c0e2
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^SourceErasurePanel once moved > lists default'"'"'s sources and jobs, says so, and sends the erasure to default from another workspace$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

Once moved, the source picker is still read from the deployment's list (no X-Workspace-Id) instead of default's.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx b/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
@@ -132,7 +132,7 @@
   const [source, setSource] = useState('')
   const [confirming, setConfirming] = useState(false)
   const [startedId, setStartedId] = useState<string | null>(null)
-  const { data: sources = [] } = useErasableSources(scope)
+  const { data: sources = [] } = useErasableSources('deployment')  // voc-eval break
   const { data: jobs = [] } = useErasureJobs(scope)
   const { status, profiles } = useScopedSourceReads(scope, pageProfiles)
   const scheduleOn = isScheduleOn(status, source)
```

## Red

```
     × lists default's sources and jobs, says so, and sends the erasure to default from another workspace 319ms
 Test Files  1 failed (1)
      Tests  1 failed | 9 skipped (10)
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > lists default's sources and jobs, says so, and sends the erasure to default from another workspace
AssertionError: expected Set{ 'deployment', …(1) } to strictly equal Set{ { workspaceId: 'ws_01JCDEFA00…' } }
- Expected
+ Received
+   "deployment",
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:138:43
```

## Green

After `SourceErasurePanel.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > lists default's sources and jobs, says so, and sends the erasure to default from another workspace 311ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > lists default's sources and jobs, says so, and sends the erasure to default from another workspace 322ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > lists default's sources and jobs, says so, and sends the erasure to default from another workspace 310ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

## Reasons

- **Tests the item.** Lists default's sources and jobs, says so, and sends the erasure to default from another workspace.
- **Real path.** A realistic leftover from before the move (the picker kept its old deployment scope) that reads a list the moved server no longer owns.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (once moved, the source picker is still read from the deployment's list (no X-Workspace-Id) instead of default's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
