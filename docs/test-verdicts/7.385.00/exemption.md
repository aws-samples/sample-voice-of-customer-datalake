---
item: 7.385.00
change: exemption unit no-behaviour d8e273e93453
proposed_by: voc-lead/1
reviewer: voc-eval/243
sha: 98abe1c11
tree: 4e627c849a6d1de034618ed492ec5762aad55473
---

## Reasons

Agreed. The reason's digest is d8e273e93453. Its one test (scripts/mock-radar-brands.test.mjs) runs under node's own test runner in validate.sh's mock step, which the gate's unit runners do not register, as for 7.365.01. It tests the dev mock, which no deployment runs; the product has nothing new to test.
