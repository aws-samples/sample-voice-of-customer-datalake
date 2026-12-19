---
item: 7.616.00
test: voc-datalake/frontend/src/api/engineeringRegistryApi.test.ts::the Registry's answers > read a run's offer with the held models and the mode (7.616.00), none and unknown when missing or off shape
digest: dfd77f3fdcc7679931dd06520cf23e957467b343f626732992048d625e39d245
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/engineeringRegistryApi.test.ts -t '^the Registry'"'"'s answers > read a run'"'"'s offer with the held models and the mode \(7\.616\.00\), none and unknown when missing or off shape$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The run listing's held models are not read.

```diff
diff --git a/voc-datalake/frontend/src/api/engineeringRegistryApi.ts b/voc-datalake/frontend/src/api/engineeringRegistryApi.ts
--- a/voc-datalake/frontend/src/api/engineeringRegistryApi.ts
+++ b/voc-datalake/frontend/src/api/engineeringRegistryApi.ts
@@ -255,7 +255,7 @@
   const record = isRecord(raw) ? raw : {}
   const roles = parseRegistry(raw).filter((card) => card.kind === 'role' && card.launchable)
   return { runsOn: Object.fromEntries(roles.map((card) => [card.id, card.runs_on])),
-    enabled: names.parse(record.bedrock_enabled), refused: refusals.parse(record.bedrock_refused),
+    enabled: names.parse(record.bedrock_enabled), refused: refusals.parse(undefined), // voc-eval break
     retentionMode: retentionMode.parse(record.fable_retention_mode) }
 }
```

## Red

```
     × read a run's offer with the held models and the mode (7.616.00), none and unknown when missing or off shape 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 10 skipped (11)
 FAIL  src/api/engineeringRegistryApi.test.ts > the Registry's answers > read a run's offer with the held models and the mode (7.616.00), none and unknown when missing or off shape
AssertionError: expected [ {}, 'inherit' ] to strictly equal [ { …(1) }, 'inherit' ]
- Expected
+ Received
-   {
-     "global.anthropic.claude-fable-5-2": "why",
-   },
+   {},
 ❯ src/api/engineeringRegistryApi.test.ts:59:48
```

## Green

After `engineeringRegistryApi.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/api/engineeringRegistryApi.test.ts > the Registry's answers > read a run's offer with the held models and the mode (7.616.00), none and unknown when missing or off shape 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/api/engineeringRegistryApi.test.ts > the Registry's answers > read a run's offer with the held models and the mode (7.616.00), none and unknown when missing or off shape 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/api/engineeringRegistryApi.test.ts > the Registry's answers > read a run's offer with the held models and the mode (7.616.00), none and unknown when missing or off shape 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

## Reasons

- **Tests the item.** Read a run's offer with the held models and the mode (7.616.00), none and unknown when missing or off shape.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the run listing's held models are not read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
