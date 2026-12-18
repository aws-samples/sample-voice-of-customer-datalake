---
item: 7.615.00
test: voc-datalake/frontend/src/assistant/components/messageParts.avatar.test.tsx::a persona answer's avatar > shows the picture while its link works
digest: acbc6ff07c4adb7fa280804f196eaf1a2753655efcc70d400f92d55ad4fbbc1e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/assistant/components/messageParts.avatar.test.tsx -t '^a persona answer'"'"'s avatar > shows the picture while its link works$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

An avatar whose link works shows the icon, never the picture.

```diff
diff --git a/voc-datalake/frontend/src/assistant/components/messageParts.tsx b/voc-datalake/frontend/src/assistant/components/messageParts.tsx
--- a/voc-datalake/frontend/src/assistant/components/messageParts.tsx
+++ b/voc-datalake/frontend/src/assistant/components/messageParts.tsx
@@ -254,7 +254,7 @@
  */
 function AnswerAvatar({ url }: Readonly<{ url: string | undefined }>) {
   const [failed, setFailed] = useState(false)
-  if (isSafeAvatar(url) && !failed) {
+  if (isSafeAvatar(url) && failed) { // voc-eval break
     return (
       <img src={url} alt="" className="h-8 w-8 flex-shrink-0 rounded-full object-cover"
         onError={() => setFailed(true)} />
```

## Red

```
     × shows the picture while its link works 78ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/assistant/components/messageParts.avatar.test.tsx > a persona answer's avatar > shows the picture while its link works
Error: expect(received).toHaveAttribute()
 ❯ src/assistant/components/messageParts.avatar.test.tsx:25:41
```

## Green

After `messageParts.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/components/messageParts.avatar.test.tsx > a persona answer's avatar > shows the picture while its link works 73ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/assistant/components/messageParts.avatar.test.tsx > a persona answer's avatar > shows the picture while its link works 75ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/assistant/components/messageParts.avatar.test.tsx > a persona answer's avatar > shows the picture while its link works 77ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** Shows the picture while its link works.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (an avatar whose link works shows the icon, never the picture), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.615.00's (voc-mp-d's 250992f78, pre-judged GO) at 2038bc33e with 7.615.00 in the tree. The break is one this test's commit was pre-judged on.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
