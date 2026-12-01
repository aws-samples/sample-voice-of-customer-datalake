---
item: 7.214.00
change: exemption all no-behaviour 60cc95a25531
proposed_by: voc-mp-e/author
reviewer: voc-eval/117
sha: dfd806e65
tree: 31268dedb7bedb595c0366673cd1621d50ac7b6a
---

## Reasons

Agreed. The change is tooling only: the dev mock's port line and ready line, and the mock-coverage step's and the mock
suites' start of it. It is 31ac84663's four files byte for byte, and no product file changes (nothing under
voc-datalake/lambda, frontend/src or lib/stacks). The dev mock is never deployed, and its hand-run port is unchanged.
So there is no product behaviour for a unit, e2e or regression test to pin, and every layer is honestly empty.

The reason describes the change accurately. Its digest is 60cc95a25531. Its three node specs, in
check-mock-coverage.test.mjs's describe 'the dev mock on a port of its own', are what it says they are:
- the mock bound on PORT=0 names a port of its own and serves on it;
- startMock() returns the port it read from the ready line, and the mock serves there;
- startMock() rejects with the mock's EADDRINUSE stderr on a port already taken.

That file runs in validate.sh's 'node: frontend mock coverage' step. The gate's runners can't register node specs, so
an exemption is the right record. They aren't registered tests, so I read them but didn't run them on breaks: the
exemption rests on there being no product code, not on them.
