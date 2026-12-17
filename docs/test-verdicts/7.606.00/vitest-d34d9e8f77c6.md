---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel once moved > lists default's sources and jobs, says so, and sends the erasure to default from another workspace
digest: 64ec3e3a1ddc6faf3bf9da023700c04f656ed2d477ab4c743635a199bd371fb9
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
@@ -140,7 +140,7 @@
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
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (11 tests | 1 failed | 10 skipped) 337ms
   ❯ SourceErasurePanel once moved (5)
     × lists default's sources and jobs, says so, and sends the erasure to default from another workspace 336ms
 Test Files  1 failed (1)
      Tests  1 failed | 10 skipped (11)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > lists default's sources and jobs, says so, and sends the erasure to default from another workspace
AssertionError: expected Set{ 'deployment', …(1) } to strictly equal Set{ { workspaceId: 'ws_01JCDEFA00…' } }
- Expected
+ Received
+   "deployment",
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:143:43
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > lists default's sources and jobs, says so, and sends the erasure to default from another workspace 357ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > lists default's sources and jobs, says so, and sends the erasure to default from another workspace 363ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > lists default's sources and jobs, says so, and sends the erasure to default from another workspace 341ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

## Reasons

- **Tests the item.** Lists default's sources and jobs, says so, and sends the erasure to default from another workspace.
- **Real path.** A realistic leftover from before the move (the picker kept its old deployment scope) that reads a list the moved server no longer owns.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (once moved, the source picker is still read from the deployment's list (no X-Workspace-Id) instead of default's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
