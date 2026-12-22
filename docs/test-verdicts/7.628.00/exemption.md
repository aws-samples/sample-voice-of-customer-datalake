---
item: 7.628.00
change: exemption e2e no-user-flow 0495affe3b68
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: f4406ff99
tree: 4834896f7203d6b0a305b53bf3974337d20e1c33
---

## Reasons

Agreed. 7.628.00 changes no screen and no flow a person can reach. Against f4406ff99 its code change is lambda/shared/avatar.py's retries (one retry layer per call: InternalServerException is retried by the image client alone, no longer also by the avatar's loop), with a comment in lambda/api/projects.py, their tests, the CHANGELOG and the version in each package.json; nothing under frontend/src. What changes is how many calls the server sends for a transient error (at most three in all), which no page shows: a persona's avatar is made or marked as not made as before, held at the unit layer by test_avatar_transient_retries.py and test_avatar_failed_flag.py.

Judged on voc-mp-work's HEAD f4406ff99 with 7.628.00's first parts applied, unstaged (voc-lead's 02:03).
