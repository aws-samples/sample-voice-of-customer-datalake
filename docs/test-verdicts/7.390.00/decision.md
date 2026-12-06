---
item: 7.390.00
change: kind feature -> fix
proposed_by: voc-mp-e/author
reviewer: 
sha: 
tree: 
---

## Reasons

Fixes only, the three follow-ups 7.338.00 named: every record of a de-identification (the boards', a membership's, a project row's and a prototype pin's) said deleted_at though nothing was deleted (now named by its action, from the one tombstone builder: the outcome deidentified_at, the attempt started_at, so an attempt a stopped job left never reads as done; a real deletion's record keeps deleted_at); the other sources the platform's own jobs file their records under (participant, memory, agent_memory_person, workspace_projects, deployment_projects, workspace_members, prioritization, unknown) could be taken by a new source profile or scraper (refused now, as asks is; feature_requests and feedback_form, an app's own source, refused for scrapers only; a stored one keeps working), and a scraper's name was compared raw though ingest stores it normalised (compared as stored now); and a scraper with no name took its URL's host as its source, so a reserved host got round the reservation (refused now). No new route, page, setting or resource. Each behaviour change is pinned by a unit test red on the base at its own assertion (registered with this item).
