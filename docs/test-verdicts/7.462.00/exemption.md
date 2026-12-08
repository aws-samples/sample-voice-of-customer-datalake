---
item: 7.462.00
change: exemption e2e no-user-flow 0b04c3dceb10
proposed_by: voc-lead/t28
reviewer: voc-eval3/1
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
---

## Reasons

Agreed. The reason's digest is 0b04c3dceb10. Read against its commit: the agent-owner step runs in voc-retention's erasure by email, with no page of its own, and the Agents page's new 409 is reached only once an erasure has taken an owner off, which a browser flow cannot stage on the mock or the live site; the retention job, the agents API (enable, Run now, resume, the write's owner condition) and the store are each judged red on their own breaks, both walls of each no-owner refusal included.
