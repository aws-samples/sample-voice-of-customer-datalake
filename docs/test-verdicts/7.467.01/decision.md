---
item: 7.467.01
change: kind feature -> fix
proposed_by: voc-lead/t28
reviewer: voc-eval/248
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
---

## Reasons

a fix of 7.462.00's landing blocker (an ownerless agent's scheduled runs lost silently), with its regression tests

Agreed. Read against its commit (f8fa1920e): the heartbeat skips an agent with no owner, named, instead of losing its scheduled runs silently (lambda/agents/heartbeat/handler.py), and 7.462.00's 409s carry codes (api/agents_handler.py, shared/agents_store.py); its regression tests (test_heartbeat_no_owner.py, test_agents_owner_codes.py, test_agents_engineering_owner_codes.py). It fixes 7.462.00's landing blocker, so fix.
