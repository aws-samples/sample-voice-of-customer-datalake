---
item: 7.627.00
test: voc-datalake/frontend/src/pages/Agents/EngineeringRunPanels.progress.test.tsx::AgentFacts: last progress > shows none for a progress time of 0 or none, and an age for a real one
digest: 4aef7472eb51360107300650efa4307b3d09bcdc48e25f6fd4c8864d5c7cfc4c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e
sha: 30e8fe5f7
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's items: a persona's avatar retries and says when it could not be made, and the document editor opens as the page alone; and 7.626.00's app store gaps closed.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/EngineeringRunPanels.progress.test.tsx -t '^AgentFacts: last progress > shows none for a progress time of 0 or none, and an age for a real one$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A progress time of 0 is shown as a date (Jan 1, 1970) again, not as none (the stuck-note fix's guard reverted).

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/EngineeringRunPanels.tsx b/voc-datalake/frontend/src/pages/Agents/EngineeringRunPanels.tsx
--- a/voc-datalake/frontend/src/pages/Agents/EngineeringRunPanels.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/EngineeringRunPanels.tsx
@@ -18,7 +18,7 @@
 /** An epoch-seconds time as an age from `now` (ms), in the reader's words; '—' for none or 0 (a lease that never
  *  reported progress is no time). */
 const sinceEpoch = (seconds: number | null, language: string, now: number) =>
-  formatRelativeDate(seconds === null || seconds <= 0 ? null : new Date(seconds * 1000).toISOString(), language, now, '—')
+  formatRelativeDate(seconds === null ? null : new Date(seconds * 1000).toISOString(), language, now, '—')
 
 /** An agent's session as the supervisor keeps it: its step, MicroVM, heartbeat, last progress, start and use. */
 export function AgentFacts({ agent, now }: Readonly<{ agent: EngineeringAgent; now: number }>) {
```

## Red

```
     × shows none for a progress time of 0 or none, and an age for a real one 38ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
 FAIL  src/pages/Agents/EngineeringRunPanels.progress.test.tsx > AgentFacts: last progress > shows none for a progress time of 0 or none, and an age for a real one
AssertionError: expected [ 'Jan 1, 1970', 'Dec 31, 1969', …(2) ] to strictly equal [ '—', '—', '—', '30 min. ago' ]
- Expected
+ Received
-   "—",
-   "—",
+   "Jan 1, 1970",
+   "Dec 31, 1969",
 ❯ src/pages/Agents/EngineeringRunPanels.progress.test.tsx:36:18
```

## Green

After `EngineeringRunPanels.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Agents/EngineeringRunPanels.progress.test.tsx > AgentFacts: last progress > shows none for a progress time of 0 or none, and an age for a real one 34ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

```
 ✓ src/pages/Agents/EngineeringRunPanels.progress.test.tsx > AgentFacts: last progress > shows none for a progress time of 0 or none, and an age for a real one 33ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

```
 ✓ src/pages/Agents/EngineeringRunPanels.progress.test.tsx > AgentFacts: last progress > shows none for a progress time of 0 or none, and an age for a real one 33ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

## Reasons

- **Tests the item.** Shows none for a progress time of 0 or none, and an age for a real one.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a progress time of 0 is shown as a date (Jan 1, 1970) again, not as none (the stuck-note fix's guard reverted)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-e's stuck-note fix, the Mac's pass-13 finding; voc-lead 12-21 22:58) at 30e8fe5f7 with 7.627.00's working tree.
