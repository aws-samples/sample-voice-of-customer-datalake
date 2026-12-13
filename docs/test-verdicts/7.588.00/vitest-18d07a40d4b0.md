---
item: 7.588.00
test: voc-datalake/lib/stacks/retention-voice-scratch.test.ts::the voice scratch erasure's grants, with -c voicePersonas=true > deletes only in the two places, in the role's own inline policy, and writes nothing there
digest: f58746a9bf5bacde5dde62525151eaf52f3685c06e92b4e3e684bc1b5d7af1ea
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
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

The owner's "Fix it first" (08:51 UTC 12-13), its erasure part (voc-lead's 09:07 (a); TENETS.md D5): with -c voicePersonas=true an erasure reaches the voice sessions' scratch.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/retention-voice-scratch.test.ts -t '^the voice scratch erasure'"'"'s grants, with -c voicePersonas=true > deletes only in the two places, in the role'"'"'s own inline policy, and writes nothing there$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The voice scratch delete statement also grants s3:PutObject.

```diff
diff --git a/voc-datalake/lib/stacks/retention-voice-scratch.ts b/voc-datalake/lib/stacks/retention-voice-scratch.ts
--- a/voc-datalake/lib/stacks/retention-voice-scratch.ts
+++ b/voc-datalake/lib/stacks/retention-voice-scratch.ts
@@ -41,7 +41,7 @@
     conditions: { StringLike: { 's3:prefix': VOICE_SCRATCH_PLACES.map((place) => `${place}*`) } },
   }), new iam.PolicyStatement({ sid: 'ReadVoiceScratchEvidence', actions: ['s3:GetObject'], resources: evidence }));
   // (No sid: the role's inline policy keeps its margin under CDK's split, as part A's delete.)
-  role.addToPolicy(new iam.PolicyStatement({ actions: ['s3:DeleteObject', 's3:DeleteObjectVersion'], resources: objects }));
+  role.addToPolicy(new iam.PolicyStatement({ actions: ['s3:DeleteObject', 's3:DeleteObjectVersion', 's3:PutObject'], resources: objects })); // voc-eval break
   const reason = 'An erasure deletes every version of a voice session whose evidence cites what it erased; the '
     + 'session id is known only from the listing: the deployment\'s scratch/voice/ and one workspace id\'s, never '
     + 'another prefix';
```

## Red

```
     × deletes only in the two places, in the role's own inline policy, and writes nothing there 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/retention-voice-scratch.test.ts > the voice scratch erasure's grants, with -c voicePersonas=true > deletes only in the two places, in the role's own inline policy, and writes nothing there
AssertionError: expected [ [ …(2) ] ] to strictly equal [ [ …(2) ] ]
- Expected
+ Received
+       "s3:PutObject",
 ❯ lib/stacks/retention-voice-scratch.test.ts:53:89
```

The failure is the test's own expectation, shown above.

## Green

After `retention-voice-scratch.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/retention-voice-scratch.test.ts > the voice scratch erasure's grants, with -c voicePersonas=true > deletes only in the two places, in the role's own inline policy, and writes nothing there 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ lib/stacks/retention-voice-scratch.test.ts > the voice scratch erasure's grants, with -c voicePersonas=true > deletes only in the two places, in the role's own inline policy, and writes nothing there 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ lib/stacks/retention-voice-scratch.test.ts > the voice scratch erasure's grants, with -c voicePersonas=true > deletes only in the two places, in the role's own inline policy, and writes nothing there 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Deletes only in the two places, in the role's own inline policy, and writes nothing there.
- **Real path.** The retention worker could write into people's voice session scratch, which an erasure never needs.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the voice scratch delete statement also grants s3:PutObject), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
