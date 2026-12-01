---
item: 7.214.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-e/author
reviewer: voc-eval/117
sha: dfd806e65
tree: 31268dedb7bedb595c0366673cd1621d50ac7b6a
---

## Reasons

Tooling only: the dev mock (voc-datalake/frontend/mock-server.js) takes PORT=0 as any free port and names its bound port; the mock-coverage gate and the mock suites' harness (frontend/scripts/check-mock-coverage.mjs, mock-server-harness.mjs) start it that way instead of probing a port first. No product, route, data or stack change: nothing under voc-datalake/lambda, frontend/src or lib/stacks; the stack baseline's version hashes only. Run by hand, the mock still listens on 3001 or the PORT given.

Agreed. The staged change is 31ac84663's four tooling files, byte for byte: mock-server.js, scripts/check-mock-coverage.mjs and its test, and scripts/mock-server-harness.mjs. Beyond those it changes only the CHANGELOG, the six version files, the stack baseline's four template hashes (which move with the version), the registry and this item's records. Nothing under voc-datalake/lambda, frontend/src or lib/stacks changes.

The dev mock is a local stand-in for the API and is never deployed. Its port line keeps the hand-run behaviour (PORT unset, empty or not a number: 3001; any other number: that port); only PORT=0, which nobody set before, is new. So the product's behaviour doesn't change, and no-behaviour is the right kind.
