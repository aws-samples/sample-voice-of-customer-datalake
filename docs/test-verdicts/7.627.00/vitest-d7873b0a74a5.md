---
item: 7.627.00
test: voc-datalake/frontend/src/components/PrototypePins/prototypePinWidgetSize.test.ts::the pin widget's size report > tells its host the page's height after the ready message, to the host's origin
digest: ec228ef541e1871acd4151ac11499657ba1f06edadeb688cf0e57fb3448345d5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 30e8fe5f733fa6d349793a5936af605babfc3928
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/PrototypePins/prototypePinWidgetSize.test.ts -t '^the pin widget'"'"'s size report > tells its host the page'"'"'s height after the ready message, to the host'"'"'s origin$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first and second parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, and voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

The widget posts its size message to any origin ('*') instead of the host's own origin. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/static/prototype-pin-widget.js
+++ b/voc-datalake/lambda/shared/static/prototype-pin-widget.js
@@ -454,1 +454,1 @@
-    window.parent.postMessage({ source: 'voc-pin-widget', type: 'size', height: height }, window.location.origin);
+    window.parent.postMessage({ source: 'voc-pin-widget', type: 'size', height: height }, '*');
```

## Red

```
 ❯ src/components/PrototypePins/prototypePinWidgetSize.test.ts (5 tests | 1 failed | 4 skipped) 170ms
   ❯ the pin widget's size report (5)
     × tells its host the page's height after the ready message, to the host's origin 160ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/PrototypePins/prototypePinWidgetSize.test.ts > the pin widget's size report > tells its host the page's height after the ready message, to the host's origin
AssertionError: expected "vi.fn()" to be called with arguments: [ …(2) ]
Received:
-     "height": 1800,
+     "formId": "pf_0123456789abcdef",
+     "review": false,
-     "type": "size",
+     "type": "ready",
+   [
+     {
+       "transferred": true,
+     },
+   ],
-   "http://localhost:3000",
+   "*",
-     "height": 1800,
+     "body": {
+       "answers": {},
+     },
+     "formId": "pf_0123456789abcdef",
+     "requestId": "v1",
-     "type": "size",
+     "type": "card",
 ❯ src/components/PrototypePins/prototypePinWidgetSize.test.ts:67:32
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/PrototypePins/prototypePinWidgetSize.test.ts > the pin widget's size report > tells its host the page's height after the ready message, to the host's origin 67ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/components/PrototypePins/prototypePinWidgetSize.test.ts > the pin widget's size report > tells its host the page's height after the ready message, to the host's origin 124ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/components/PrototypePins/prototypePinWidgetSize.test.ts > the pin widget's size report > tells its host the page's height after the ready message, to the host's origin 91ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (the owner's items 7, 6, 3a and 3b: the card row, every section's New, the prototype's designed length and its actions bar)'s rules, the one the break above breaks (the widget posts its size message to any origin ('*') instead of the host's own origin).
- **real_path**: it drives the product's own code (prototype-pin-widget.js) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
