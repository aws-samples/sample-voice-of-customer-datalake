---
item: 7.271.00
change: exemption all no-behaviour 1dd3ff65432f
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/186
sha: e6235f5dd
tree: 65790339ccac6013362cda212d5a1e0cef3a1032
---

## Reasons

Agreed. The reason's digest is 1dd3ff65432f, and it describes the release as staged: `git diff --cached --stat HEAD`
on 65790339 lists one new test file (test_mcp_credential_pin_stale_claim.py), the MCP gate's module floors
(scripts/mcp_gate.py, CI tooling), CHANGELOG, the decision record, the registry, my seven 7.268.00 verdicts, the version
files and the CDK baseline: no production code, route, stack or stored data, so no behaviour a person or a caller sees
changes, in any layer. What it registers is accepted under 7.268.00, each test red at its own assertion on its rule's
break.
