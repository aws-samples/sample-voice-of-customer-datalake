---
item: 7.279.01
change: exemption all no-behaviour 7ae6b020ae04
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/198
sha: 8a248978c
tree: 942a1bc27de09bc1e0a1777fab9db0c3e5cbe920
---

## Reasons

Agreed. The reason's digest is 7ae6b020ae04, and it describes what 0e31dad55 carries: one test of write_notes' six-digit
subject limit (test_engineering_kb_findings.py, registered under 7.279.00 and accepted there, red at its own
assertion with the digit limit dropped) and a phrase in 7.279.00's CHANGELOG Tests line. No production code, route,
stack or stored data, so no behaviour a person or a caller sees changes, in any layer.
