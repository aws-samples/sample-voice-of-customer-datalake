---
item: 7.556.00
test: voc-datalake/lib/stacks/api-request-models.test.ts::the beacons' model, the submission's since 7.556.00 > says nothing of event: the handler judges it (feedback_form_handler.py _validated_event)
digest: 1cda53e7e45190c0947415ebbd555e8244c1a454bea9793b1e7db9a8857afc00
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g
sha: 36dd9f74d1622ad2eceebeec74b20ace646a0230
tree: cf4895b7ce939abe50d5cc610e1efd2a7e0a7352
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

VocApiStack gives one resource back, with no change for the widget's beacons, so that the projects API's participant-links grant fits under the 426 gate.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-request-models.test.ts -t '^the beacons'"'"' model, the submission'"'"'s since 7\.556\.00 > says nothing of event: the handler judges it \(feedback_form_handler\.py _validated_event\)$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run
changes), from the root of my scratch tree at 36dd9f74d (the same code as voc-mp-work's HEAD).

## Break

In `voc-datalake/lib/stacks/api-request-models.ts`, `text: { type: STRING, minLength: 1 },` became `text: { type: STRING, minLength: 1 },
    event: { type: OBJECT, maxProperties: 1 },  // voc-eval3 break`. In my scratch tree at train 49's freeze (36dd9f74d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/stacks/api-request-models.ts b/voc-datalake/lib/stacks/api-request-models.ts
index 95f7ea40a..8ead7ddf0 100644
--- a/voc-datalake/lib/stacks/api-request-models.ts
+++ b/voc-datalake/lib/stacks/api-request-models.ts
@@ -69,6 +69,7 @@ const feedbackFormSubmission: apigateway.JsonSchema = {
   // the handler; a version 2 response (schema v2, 7.55.00) sends `answers` instead, and a beacon `event`.
   properties: {
     text: { type: STRING, minLength: 1 },
+    event: { type: OBJECT, maxProperties: 1 },  // voc-eval3 break
     // A version 2 response (lambda/shared/forms_v2_responses.py check_envelope): its answers keyed by question id
     // (no other key: an id is `q_…`), its hidden values keyed by hidden-field id, the revision it answered, its
     // language, the ending its logic reached and the form's id. The handler checks every value against the form's
```

## Red

```
 × lib/stacks/api-request-models.test.ts > the beacons' model, the submission's since 7.556.00 > says nothing of event: the handler judges it (feedback_form_handler.py _validated_event) 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  lib/stacks/api-request-models.test.ts > the beacons' model, the submission's since 7.556.00 > says nothing of event: the handler judges it (feedback_form_handler.py _validated_event)
AssertionError: expected [ 'text', 'event', 'answers', …(14) ] to not include 'event'
```

## Green

Three runs after restoring the file (byte-equal), one at a time.

```
 ✓ lib/stacks/api-request-models.test.ts > the beacons' model, the submission's since 7.556.00 > says nothing of event: the handler judges it (feedback_form_handler.py _validated_event) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ lib/stacks/api-request-models.test.ts > the beacons' model, the submission's since 7.556.00 > says nothing of event: the handler judges it (feedback_form_handler.py _validated_event) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ lib/stacks/api-request-models.test.ts > the beacons' model, the submission's since 7.556.00 > says nothing of event: the handler judges it (feedback_form_handler.py _validated_event) 13ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

The model says nothing of event; the handler judges it. Real path: the stack's own `PUBLIC_BODY_MODELS` (the model the stack synthesizes), read by the test; nothing mocked. Not a tautology: the expected keys and the strict model's `test` are the test's own literals. Red on this break at its own expect (an AssertionError); green 3/3 after the restore. Pre-judged GO by me on its commit (voc-mp-g's 7.588.00, c03fe03c2; voc-lead.md 14:3x), its break run again here at the freeze.
