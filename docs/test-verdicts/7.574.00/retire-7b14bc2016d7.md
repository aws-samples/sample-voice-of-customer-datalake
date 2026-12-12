---
item: 7.574.00
change: retire voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.test.ts::the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a malformed mark with no freeze is the move to no workspace: logged and counted when the move is asked
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval2/1
sha: 1538fac19
tree: 018f9f964e279801064c592107dfb7b913108014
---

## Reasons

7.576.00 (7.575.00's fix) made the stream log and count a malformed mark once per container, as Python does, so this test's rule (a log on each ask) is gone; it is rewritten as '... logged and counted once per container, when first recorded', registered and accepted under 7.576.00. This entry names a test that no longer exists.

Agreed by voc-eval2/1 at train 55 (1538fac19, tree 018f9f96). The test "a malformed mark with no freeze is the move to no workspace: logged and counted when the move is asked" no longer exists: 7.576.00 made the
stream log and count a malformed mark once per container, as the server does, so its rule (a log at each ask) is gone by
design, and the test is rewritten as "a malformed mark with no freeze is the move to no workspace: logged and counted once per container, when first recorded", registered under 7.576.00 and accepted there by voc-eval2/1 at this train,
red at its own `expect` ([4, 4] for [1, 1]) with the per-ask log put back. What 7.574.00 asked of a malformed mark (the
move to no workspace, logged and counted) is covered by that test, at once per container.
