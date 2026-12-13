---
item: 7.526.00
test: voc-datalake/frontend/src/components/SourcesManager/erasureEngineeringRuns.test.tsx::an erasure's engineering runs still under way > reads the flag from the job row, absent or malformed reading as unknown
digest: b05147c5b5f79801e994223dd1a33749905fb415188901d8c49778fafd928f6a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-r2 follow-up (7.526.00, kind fix; train 34's carry review): a live engineering run naming the person made
`board_ballots_complete` false, so the erasure panel said the prioritization ballots were not erased and asked for a
rerun for them. The fix gives the runs their own flag (`engineering_runs_complete`) and panel step; the ballots' flag
reads the ballots alone again. No route, grant or row kind is new.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasureEngineeringRuns.test.tsx -t '^an erasure'"'"'s engineering runs still under way > reads the flag from the job row, absent or malformed reading as unknown$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the
root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. The author's
tree was not edited.

## Break

The fix reverted: its own production change undone (the SPA's erasure outcome, its parts and the job row's field), the code as it stood before 7.526.00 (8c3db52c0's for these files). (Refitted at train 58, on the landing fix's tree 87e705c5, where the code under the old break moved: The job row's engineering_runs_complete reads a malformed value as false (the runs not complete) instead of unknown, breaking the rule that an absent or malformed flag reads as unknown.) In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/api/sourceProfilesApi.ts
+++ b/voc-datalake/frontend/src/api/sourceProfilesApi.ts
@@ -1,1 +1,1 @@
-  engineering_runs_complete: optionalFlag,
+  engineering_runs_complete: z.boolean().optional().catch(false), // voc-eval2 break
```

## Red

```
   → expected [ false, true, undefined, false ] to strictly equal [ false, true, undefined, undefined ]
 FAIL  src/components/SourcesManager/erasureEngineeringRuns.test.tsx > an erasure's engineering runs still under way > reads the flag from the job row, absent or malformed reading as unknown
AssertionError: expected [ false, true, undefined, false ] to strictly equal [ false, true, undefined, undefined ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/components/SourcesManager/erasureEngineeringRuns.test.tsx > an erasure's engineering runs still under way > reads the flag from the job row, absent or malformed reading as unknown 4ms
Test Files  1 passed (1)
Tests  1 passed | 9 skipped (10)
```

```
✓ src/components/SourcesManager/erasureEngineeringRuns.test.tsx > an erasure's engineering runs still under way > reads the flag from the job row, absent or malformed reading as unknown 4ms
Test Files  1 passed (1)
Tests  1 passed | 9 skipped (10)
```

```
✓ src/components/SourcesManager/erasureEngineeringRuns.test.tsx > an erasure's engineering runs still under way > reads the flag from the job row, absent or malformed reading as unknown 4ms
Test Files  1 passed (1)
Tests  1 passed | 9 skipped (10)
```

## Reasons

- **tests_item**: the erasure panel's engineering runs step, as the test names it: reads the flag from the job row, absent or malformed reading as unknown.
- **real_path**: the SPA's own erasure outcome (`frontend/src/components/SourcesManager/erasureOutcome.ts`, `erasureParts.tsx`) over the job row as `sourceProfilesApi.ts` reads it.
- **fails_on_break**: with the fix reverted (the break above), the test is red at its own `expect` (Red).
- **not_tautology**: the expected states and words are the test's literals, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, network or sleep.
- **runs_in_gate**: an `it` of a `describe` in the frontend's vitest files, with no skip.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
