---
item: 7.192.00
test: voc-datalake/frontend/src/pages/ProjectDetail/voice/VoiceSessionModal.test.tsx::VoiceSessionModal > asks the relay to end a live session when the dialog goes away
digest: 49612ea966a94cc3e41da8b7bc542f68e82076efec0891d853d94fa8fc589b3d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The comment rail notices a change of the document's text that comes while it is starting to watch it, and three specs that sometimes failed in a full validate now pass every time: the comment layout measures once more as its watch starts, the voice connection clears its end's grace and release timers when the session closes or the host comes back, and the document surface's spec loads the canvas editor's code while vitest collects it.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/voice/VoiceSessionModal.test.tsx -t '^VoiceSessionModal > asks the relay to end a live session when the dialog goes away$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5
prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose
`voc-datalake/frontend/src` was made equal to the author's staged tree (48c8e3e8; nothing unstaged), with the same
top-level frontend files (only the version in package.json and its lock differ). The four files passed 53 there
before the breaks. The author's tree was not edited. Recorded at a7c576ec6, as the author asked.

## Break

The voice session's effect no longer releases its connection on cleanup (`return connection.release` becomes `return () => undefined`), so a dialog that goes away sends no End.

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/voice/useVoiceSession.ts b/voc-datalake/frontend/src/pages/ProjectDetail/voice/useVoiceSession.ts
--- a/voc-datalake/frontend/src/pages/ProjectDetail/voice/useVoiceSession.ts
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/voice/useVoiceSession.ts
@@ -77,7 +77,7 @@
   }))
   useEffect(() => {
     connection.connect()
-    return connection.release
+    return () => undefined
   }, [connection])
   useEffect(() => {
     globalThis.addEventListener('pagehide', recorder.pageHidden)
```

## Red

```
     × asks the relay to end a live session when the dialog goes away 5102ms
 Test Files  1 failed (1)
      Tests  1 failed | 13 skipped (14)
 FAIL  src/pages/ProjectDetail/voice/VoiceSessionModal.test.tsx > VoiceSessionModal > asks the relay to end a live session when the dialog goes away
AssertionError: expected [] to strictly equal [ { type: 'end' } ]
- Expected
+ Received
- [
-   {
-     "type": "end",
-   },
- ]
+ []
 ❯ src/pages/ProjectDetail/voice/VoiceSessionModal.test.tsx:174:53
 ❯ runWithExpensiveErrorDiagnosticsDisabled node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback node_modules/@testing-library/dom/dist/wait-for.js:118:16
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/pages/ProjectDetail/voice/VoiceSessionModal.test.tsx > VoiceSessionModal > asks the relay to end a live session when the dialog goes away 151ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

```
✓ src/pages/ProjectDetail/voice/VoiceSessionModal.test.tsx > VoiceSessionModal > asks the relay to end a live session when the dialog goes away 148ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

```
✓ src/pages/ProjectDetail/voice/VoiceSessionModal.test.tsx > VoiceSessionModal > asks the relay to end a live session when the dialog goes away 149ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

## Reasons

- **Tests the item.** A live voice session's dialog is closed (unmounted); the relay must be asked to end the session (one `{ type: 'end' }`).
- **Real path.** The real VoiceSessionModal and useVoiceSession in the suite's DOM over the WebSocket and audio doubles.
- **Not a tautology.** The expected texts, names and counts are literals of the test, read from the DOM or the fake
  timers, not values the code under test computed.
- **Fails on the break.** With the cleanup not releasing the connection, no End is sent (line 151).
- **Stable.** Green 3/3 after the restore, and the four files 53 passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/118 on voc-lead's carry of voc-mp-e's 2c58e9248 as 7.215.00 (tree eb0ffb2b, at 67dc27ecc): the suite's vitest.config.ts now starts its workers with --disable-wasm-trap-handler, which moved the digest; the test is unchanged. The same break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05 with its staged landing fixes): 7.414.00 and the train's landing fix edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
