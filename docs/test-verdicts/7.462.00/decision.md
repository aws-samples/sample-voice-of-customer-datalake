---
item: 7.462.00
change: kind feature -> fix
proposed_by: voc-lead/t28
reviewer: voc-eval/248
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
---

## Reasons

a fix of an erasure gap TENETS.md D5 named: an agent's owner_sub and owner_username (VBF-2 part b2), with its regression tests

Agreed. Read against its commit (4db5b1943): an erasure by email now turns off an agent whose owner was the person and clears its owner_sub and owner_username (lambda/jobs/retention/person_fields.py, shared/agents_store.py, api/agents_handler.py, the retention worker's grants), the gap TENETS.md D5 named in VBF-2's table; its tests (test_agent_owner_erasure.py, test_agents_owner_first.py) pin the erasure's reach and the 409s. It closes a named privacy gap rather than adding something new, so fix.
