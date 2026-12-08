---
item: 7.435.00
change: exemption e2e no-user-flow bc0e12db423b
proposed_by: voc-lead/author
reviewer: voc-eval3/1
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 61b26226a97ab64bf130423aa71082431de16b50
---

## Reasons

Agreed. The reason's digest is bc0e12db423b. Read against its commit: the radar-reviews step (scripts/workspaces/migrate_copy.py, migration_radar_reviews.py), run from a checkout against a deployment by an operator, never by a person through the app. It also changes voc-retention's erasure filter (shared/retention.py), but only for default's copied reviews while default is `migrating`, a state only M2 makes: no person's action reaches it, so no e2e flow can; the erasure job's own end-to-end unit case over moto holds it, red when the copy is missed and when the email path takes it too.
