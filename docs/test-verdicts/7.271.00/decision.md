---
item: 7.271.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-d/author
reviewer: voc-eval/186
sha: e6235f5dd
tree: 97cf2d1154b6641e3d4121f4e38fa6afabfbc1f3
---

## Reasons

Tests only, for 7.268.00's (3h-S9) review follow-ups: a new test pins a stale claim's pin as the one 404 (the code already answers it), and six existing S9 tests are registered under 7.268.00 (three pytest, three CDK IAM cases). No code, route, data or UI changes; nothing a user gets.

Agreed. `git diff --cached --stat HEAD` is one new test file (test_mcp_credential_pin_stale_claim.py), the MCP gate's module floors (scripts/mcp_gate.py: the pin modules' test counts, CI tooling), CHANGELOG, this record, the registry, the version files and the baseline: no production code, so nothing a person or a caller sees changes. The seven entries it registers under 7.268.00 are accepted there, each red at its own assertion on its rule's break: the stale claim (the pin's 404 without its code), a claim naming no workspace read as viewable, a blank stored workspace counted as open, the catalogue's refusal answered as an internal error, and the three IAM cases (the endpoint's status grant removed, the workspace project META grant removed, a Query added to the pin's read). On the stale claim: with the other workspace's NotFoundError read as viewable the test fails too, but by a ValidationError escaping `_pin`, not at its assertion, so it is recorded on the code break.
