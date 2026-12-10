---
item: 7.526.00
test: voc-datalake/frontend/src/components/SourcesManager/erasureEngineeringRuns.test.tsx::an erasure's engineering runs still under way > asks for the runs to end, then a rerun, as a step of its own and not the ballots'
digest: ee89ea4d9c8bc57c7df708e5638c1769240ad559fa1c80ddcc74bbb8b9ec4fcf
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasureEngineeringRuns.test.tsx -t '^an erasure'"'"'s engineering runs still under way > asks for the runs to end, then a rerun, as a step of its own and not the ballots'"'"'$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the
root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. The author's
tree was not edited.

## Break

The fix reverted: its own production change undone (the SPA's erasure outcome, its parts and the job row's field), the code as it stood before 7.526.00 (8c3db52c0's for these files). In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/api/sourceProfilesApi.ts
+++ b/voc-datalake/frontend/src/api/sourceProfilesApi.ts
@@ -336,9 +336,6 @@ const ErasureJobSchema = z.object({
    *  apply (no user pool, an older job). */
   board_ballots_walked: optionalFlag,
   board_ballots_complete: optionalFlag,
-  /** 7.526.00: whether that walk ended with no engineering run under way naming the person
-   *  (`engineering_runs_under_way` 0; the field its own rerun rule reads); absent when the phase did not apply. */
-  engineering_runs_complete: optionalFlag,
   /** 7.93.00: the run's review registries check, whether it owes its lineage marks (with why and what happens next,
    *  the server's text) and whether it replayed what an earlier run owed. */
   review_registries: z.enum(REVIEW_REGISTRIES).optional().catch(undefined),
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureOutcome.ts
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureOutcome.ts
@@ -21,10 +21,6 @@
  *   (no user pool, or a job from before 7.170.00) asks nothing. One account unverified for both the agents' memory and
  *   the ballots is one step (`unverifiedAccounts`). A workspace's own erasure is told nothing of a deployment account
  *   (the worker reads one held unverified as no account there), so the same rule reads it;
- * - (7.526.00) the engineering runs still under way that name the person (`engineering_runs_complete` false with
- *   `engineering_runs_under_way` above 0, the deployment's erasure with the engineering agents): stop or finish each,
- *   then submit again (`engineeringRuns`); a walk that did not end leaves both flags false, and the ballots' rerun
- *   already asks for it;
  * - files left to review (either list's keys or `more`, or a product document not checked), then owed lineage a later
  *   run makes.
  * What a later job resolves (`jobReport`'s `resolved`), only on positive proof from a completed job of the same scope started
@@ -35,8 +31,7 @@
  * - each rerun on its own, by a later run of the same erasure (value hash, field, source, workspace): the participants
  *   and their malformed or kept rows by `participants_complete` true with none malformed or kept, the deployment's
  *   projects by `deployment_projects_walked` true, the agents' memory (either step) by `agent_memory_complete` true,
- *   the prioritization ballots (either step) by `board_ballots_complete` true, the engineering runs by
- *   `engineering_runs_complete` true.
+ *   the prioritization ballots (either step) by `board_ballots_complete` true.
  *   A missing field is never proof. Malformed project ids are never resolved: their counter is on the row only once
  *   above 0, so a later run's row without it proves nothing (docs/multi-workspace.md, 3g-ui).
  *
@@ -111,7 +106,6 @@ export type FollowUp =
   | { kind: 'agentMemoryAccounts'; accounts: number }
   | { kind: 'boardBallots' }
   | { kind: 'boardBallotsAccounts'; accounts: number }
-  | { kind: 'engineeringRuns'; runs: number }
   | { kind: 'unverifiedAccounts'; accounts: number }
   | { kind: 'lineageOwed'; code: ErasureJob['lineage_owed_reason']; reason: string }
   | { kind: 'filesToReview' }
@@ -120,11 +114,10 @@ type Kind = FollowUp['kind']
 /** The steps a later run of the same erasure can resolve, each by its own proof (`PROOF`); `Resolved` adds owed
  *  lineage, which a later run of any erasure of the scope can make. */
 type ResolvableKind = 'malformedRows' | 'indexRowsKeptAgain' | 'participants' | 'deploymentProjects' | 'agentMemory'
-  | 'agentMemoryAccounts' | 'boardBallots' | 'boardBallotsAccounts' | 'unverifiedAccounts' | 'engineeringRuns'
+  | 'agentMemoryAccounts' | 'boardBallots' | 'boardBallotsAccounts' | 'unverifiedAccounts'
 type Resolved = 'lineage' | ResolvableKind
 
-const RERUN_KINDS: ReadonlySet<Kind> = new Set<Kind>(['participants', 'deploymentProjects', 'agentMemory', 'boardBallots',
-  'engineeringRuns'])
+const RERUN_KINDS: ReadonlySet<Kind> = new Set<Kind>(['participants', 'deploymentProjects', 'agentMemory', 'boardBallots'])
 /** The steps an erasure by the account's verified address finishes (an account held the address unverified). */
 const VERIFIED_ADDRESS_KINDS: ReadonlySet<Kind> = new Set<Kind>(['agentMemoryAccounts', 'boardBallotsAccounts',
   'unverifiedAccounts'])
@@ -141,7 +134,6 @@ const PROOF: Record<ResolvableKind, (later: ErasureJob) => boolean> = {
   boardBallots: (later) => later.board_ballots_complete === true,
   boardBallotsAccounts: (later) => later.board_ballots_complete === true,
   unverifiedAccounts: (later) => later.agent_memory_complete === true && later.board_ballots_complete === true,
-  engineeringRuns: (later) => later.engineering_runs_complete === true,
 }
 
 function participantsDone(later: ErasureJob): boolean {
@@ -223,11 +215,7 @@ function emailSteps(job: ErasureJob, jobs: readonly ErasureJob[]): FollowUp[] {
   const projects: FollowUp[] = job.workspace_id === undefined
     && (job.deployment_projects_walked !== true || job.pins_walked !== true)
     ? [{ kind: 'deploymentProjects' }] : []
-  // 7.526.00: the runs under way that name the person, a step of their own (the ballots' flag no longer counts them).
-  // A walk that did not end leaves both flags false with no run counted: the ballots' rerun asks for that already.
-  const runs: FollowUp[] = job.engineering_runs_complete === false && job.engineering_runs_under_way > 0
-    ? [{ kind: 'engineeringRuns', runs: job.engineering_runs_under_way }] : []
-  return [...participantSteps(job, jobs), ...projects, ...directorySteps(job), ...runs]
+  return [...participantSteps(job, jobs), ...projects, ...directorySteps(job)]
 }
 
 function hasFilesToReview(job: ErasureJob): boolean {
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
@@ -181,7 +181,6 @@ function useFollowUpText(job: ErasureJob): (step: FollowUp) => string {
       case 'malformedProjectIds': return t('followUp.malformedProjectIds', { count: step.ids })
       case 'agentMemoryAccounts': return t('followUp.agentMemoryAccounts', { count: step.accounts })
       case 'boardBallotsAccounts': return t('followUp.boardBallotsAccounts', { count: step.accounts })
-      case 'engineeringRuns': return t('followUp.engineeringRuns', { count: step.runs, rerun: rerun(step) })
       case 'unverifiedAccounts': return t('followUp.unverifiedAccounts', { count: step.accounts })
       case 'lineageOwed': return lineage(step)
       case 'filesToReview': return t('followUp.filesToReview')
```

## Red

```
   → expected [] to strictly equal [ Array(1) ]
 FAIL  src/components/SourcesManager/erasureEngineeringRuns.test.tsx > an erasure's engineering runs still under way > asks for the runs to end, then a rerun, as a step of its own and not the ballots'
AssertionError: expected [] to strictly equal [ Array(1) ]
- Expected
+ Received
     40|     expect(report.steps).toStrictEqual([{ kind: 'engineeringRuns', run…
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/components/SourcesManager/erasureEngineeringRuns.test.tsx > an erasure's engineering runs still under way > asks for the runs to end, then a rerun, as a step of its own and not the ballots' 4ms
Test Files  1 passed (1)
Tests  1 passed | 5 skipped (6)
```

```
✓ src/components/SourcesManager/erasureEngineeringRuns.test.tsx > an erasure's engineering runs still under way > asks for the runs to end, then a rerun, as a step of its own and not the ballots' 4ms
Test Files  1 passed (1)
Tests  1 passed | 5 skipped (6)
```

```
✓ src/components/SourcesManager/erasureEngineeringRuns.test.tsx > an erasure's engineering runs still under way > asks for the runs to end, then a rerun, as a step of its own and not the ballots' 4ms
Test Files  1 passed (1)
Tests  1 passed | 5 skipped (6)
```

## Reasons

- **tests_item**: the erasure panel's engineering runs step, as the test names it: asks for the runs to end, then a rerun, as a step of its own and not the ballots'.
- **real_path**: the SPA's own erasure outcome (`frontend/src/components/SourcesManager/erasureOutcome.ts`, `erasureParts.tsx`) over the job row as `sourceProfilesApi.ts` reads it.
- **fails_on_break**: with the fix reverted (the break above), the test is red at its own `expect` (Red).
- **not_tautology**: the expected states and words are the test's literals, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, network or sleep.
- **runs_in_gate**: an `it` of a `describe` in the frontend's vitest files, with no skip.
