---
item: 7.162.00
test: voc-datalake/frontend/src/workspace/workspacePath.test.ts::suggestWorkspaceSlug > drops the accents (NFKD, ASCII only)
digest: 54a0b3caf68dbe197c13398c2a7585411f91dff74c66956ee908bce98d72556e
verdict: ACCEPT
evaluator: voc-eval/118
author: voc-mp-b/author
sha: 67dc27ecc
tree: eb0ffb2b045b3ed4891a68c4570a27e8539418ef
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Create a workspace suggests an address from the workspace's name (optional): the name spelled plainly in ASCII (accents dropped by NFKD, a few letters folded), lower-cased, runs of anything else one hyphen, offered beside the address field with a "Use it" button that fills the field and moves the focus to it.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspace/workspacePath.test.ts -t '^suggestWorkspaceSlug > drops the accents \(NFKD, ASCII only\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to voc-lead's staged carry (f7237da3, voc-mp-work; nothing unstaged). The file passed 62 there before the break. voc-lead's tree was not edited. Recorded at 9254e55a0 (7.149.01, on origin), the carry's base: the first record (voc-eval2/1) sat at 4dc79ff10, which is not on origin.

## Break

The NFKD step is taken out of the suggestion, so an accented letter is dropped instead of spelled plainly (the first record's break).

```diff
diff --git a/voc-datalake/frontend/src/workspace/workspacePath.ts b/voc-datalake/frontend/src/workspace/workspacePath.ts
--- a/voc-datalake/frontend/src/workspace/workspacePath.ts
+++ b/voc-datalake/frontend/src/workspace/workspacePath.ts
@@ -64,7 +64,7 @@
  * but a-z and 0-9 becomes one hyphen, none at either end; cut to {@link SLUG_MAX_LENGTH}, then trimmed again.
  */
 export function suggestWorkspaceSlug(name: string): string | null {
-  const slug = name.replace(/[ßłŁæÆøØđĐ]/g, (letter) => FOLDED_LETTERS[letter] ?? letter).normalize('NFKD').replace(/[^\p{ASCII}]/gu, '').toLowerCase()
+  const slug = name.replace(/[ßłŁæÆøØđĐ]/g, (letter) => FOLDED_LETTERS[letter] ?? letter).replace(/[^\p{ASCII}]/gu, '').toLowerCase()
     .replace(/[^a-z0-9]+/g, '-')
     // One hyphen at most at each end now (each run became one).
     .replace(/^-|-$/g, '')
```

## Red

```
     × drops the accents (NFKD, ASCII only) 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 61 skipped (62)
 FAIL  src/workspace/workspacePath.test.ts > suggestWorkspaceSlug > drops the accents (NFKD, ASCII only)
AssertionError: expected 'caf-field-ops' to be 'cafe-field-ops' // Object.is equality
Expected: "cafe-field-ops"
Received: "caf-field-ops"
 ❯ src/workspace/workspacePath.test.ts:35:52
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/workspace/workspacePath.test.ts > suggestWorkspaceSlug > drops the accents (NFKD, ASCII only) 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 61 skipped (62)
```

```
✓ src/workspace/workspacePath.test.ts > suggestWorkspaceSlug > drops the accents (NFKD, ASCII only) 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 61 skipped (62)
```

```
✓ src/workspace/workspacePath.test.ts > suggestWorkspaceSlug > drops the accents (NFKD, ASCII only) 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 61 skipped (62)
```

## Reasons

- **Tests the item.** A name with accents must be suggested spelled plainly in ASCII ("Café field ops" → "cafe-field-ops").
- **Real path.** The real `suggestWorkspaceSlug`; nothing mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With NFKD gone, the accented letter is dropped (line 35).
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/118 on voc-lead's carry of voc-mp-e's 2c58e9248 as 7.215.00 (tree eb0ffb2b, at 67dc27ecc): the suite's vitest.config.ts now starts its workers with --disable-wasm-trap-handler, which moved the digest; the test is unchanged. The same break; the Break, Red and Green above are this run's.
