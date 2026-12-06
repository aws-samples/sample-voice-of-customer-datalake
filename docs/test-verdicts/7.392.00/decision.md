---
item: 7.392.00
change: kind feature -> plumbing
proposed_by: voc-mp-e/author
reviewer: voc-eval/244
sha: de1b9b9d9
tree: ac79cf733585e7e2699cc942537962c962e6faa9
---

## Reasons

Plumbing: S12a-2's agent part makes an agent's or workflow's call into the domain routes (agents/principal.py call) name the run's workspace as its X-Workspace-Id whenever its claims carry it (voc:workspace; the conductor's pin resolve and verify still build claims without it: 3g3-r's), and refuse a claim that is not a well-formed workspace id. No run carries a workspace today: the run's Lambdas refuse a state naming one (agents/runtime.py require_deployment, AGENT_RUNS_STORE) until 3g3-r, so agent_claims never sets the claim in production and every call sends exactly the event it sent before; nothing a person does or sees changes. The rest is the operator's dry run (M1's s12a now checks the part, s12a_agents no longer declared) and docs. No route, page, setting, grant or resource; nothing read from AWS. Each behaviour is pinned by a unit test red on the base at its own assertion (registered with this item); the e2e layer a feature needs has nothing to drive until 3g3-r lets a run start in a workspace.

Agreed. An agent's or workflow's project call names the run's workspace when its claims carry one, and refuses a malformed one; no run carries a workspace until 3g3-r (the run's Lambdas refuse one), so nothing a person does or sees changes and the e2e layer has nothing to drive yet. Its unit tests drive the real call and the dry run's check, each red at its own assertion on a break of its rule.
