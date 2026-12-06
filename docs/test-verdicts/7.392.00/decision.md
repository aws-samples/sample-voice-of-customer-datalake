---
item: 7.392.00
change: kind feature -> plumbing
proposed_by: voc-mp-e/author
reviewer: 
sha: 
tree: 
---

## Reasons

Plumbing: S12a-2's agent part makes an agent's or workflow's call into the domain routes (agents/principal.py call) name the run's workspace as its X-Workspace-Id whenever its claims carry it (voc:workspace; the conductor's pin resolve and verify still build claims without it: 3g3-r's), and refuse a claim that is not a well-formed workspace id. No run carries a workspace today: the run's Lambdas refuse a state naming one (agents/runtime.py require_deployment, AGENT_RUNS_STORE) until 3g3-r, so agent_claims never sets the claim in production and every call sends exactly the event it sent before; nothing a person does or sees changes. The rest is the operator's dry run (M1's s12a now checks the part, s12a_agents no longer declared) and docs. No route, page, setting, grant or resource; nothing read from AWS. Each behaviour is pinned by a unit test red on the base at its own assertion (registered with this item); the e2e layer a feature needs has nothing to drive until 3g3-r lets a run start in a workspace.
