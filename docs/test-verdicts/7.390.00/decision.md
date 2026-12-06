---
item: 7.390.00
change: kind feature -> fix
proposed_by: voc-mp-e/author
reviewer: voc-eval/244
sha: de1b9b9d9
tree: ac79cf733585e7e2699cc942537962c962e6faa9
---

## Reasons

Fixes only, the three follow-ups 7.338.00 named: every record of a de-identification (the boards', a membership's, a project row's and a prototype pin's) said deleted_at though nothing was deleted (now named by its action, from the one tombstone builder: the outcome deidentified_at, the attempt started_at, so an attempt a stopped job left never reads as done; a real deletion's record keeps deleted_at); the other sources the platform's own jobs file their records under (participant, memory, agent_memory_person, workspace_projects, deployment_projects, workspace_members, prioritization, unknown) could be taken by a new source profile or scraper (refused now, as asks is; feature_requests and feedback_form, an app's own source, refused for scrapers only; a stored one keeps working), and a scraper's name was compared raw though ingest stores it normalised (compared as stored now); and a scraper with no name took its URL's host as its source, so a reserved host got round the reservation (refused now). No new route, page, setting or resource. Each behaviour change is pinned by a unit test red on the base at its own assertion (registered with this item).

Agreed. Each change corrects what was wrong: records of a de-identification said `deleted_at` though nothing was deleted, and the sources the platform's own jobs file their records under could be taken by a new source profile or scraper (a raw spelling or a nameless scraper's host got round it). No route, page, setting or resource is new. Each of its registered tests is red at its own assertion with its fix taken back to the base's behaviour, so each is a regression test.
