---
item: 7.433.00
change: exemption e2e no-user-flow 5eb88600633e
proposed_by: voc-lead/t26
reviewer: voc-eval3/1
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 61b26226a97ab64bf130423aa71082431de16b50
---

## Reasons

Agreed. The reason's digest is 5eb88600633e. Read against its commit: the agent-runs step (scripts/workspaces/migrate_copy.py, migration_agent_runs.py), run from a checkout against a deployment by an operator, never by a person through the app. It also changes the workspace export's manifest (jobs/workspace_export/agents.py, entities.py), but only for registry rows the step itself writes in default (a copied run's `RUN#` row): no person's action makes one, so no e2e flow can reach the change before an operator's M2 run, and the export's own unit case holds it (red on its break).
