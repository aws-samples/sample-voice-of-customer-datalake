---
item: 7.584.00
change: retire voc-datalake/frontend/src/workspaceTabs.lockstep.test.ts::the every-tab walk's list, held to the router > gives every route not walked its reason, and every tab the mock skips its reason
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

A check of the every-tab walk's own list (frontend/e2e/lib/workspaceTabs.json, an e2e fixture) against itself or against the API tests' tables: no break in product code can make it fail, so the gate cannot accept it ("workspaceTabs.json is not product code", voc-eval2's 22:37 12-13). It stays in the suite and runs in every gate as a tooling check; 7.584.00's rule stays pinned by its Playwright step on the dev mock and its two router lockstep tests, each accepted.

Reviewed and agreed by voc-eval2/1 at train 58 (ad1817090, tree 87e705c5), as my 22:37 asked. This test holds the every-tab walk's own list (frontend/e2e/lib/workspaceTabs.json, an e2e fixture) to itself or to the API tests' tables, so no break in product code can fail it, and the gate refuses a break of the fixture (not product code): its record cannot be made. It is a check on test support, as test_check_tests_assert.py is, and keeps running in the gate. The walk's rule stays pinned under 7.584.00 by its Playwright step (someone outside A gets not-found at each of A's tabs, accepted on a break in WorkspaceGate.tsx) and by the two router lockstep tests (accepted on breaks in routes.tsx). My unaccepted record of it (its pytest- or vitest- file beside this one) can be dropped with the retire.
