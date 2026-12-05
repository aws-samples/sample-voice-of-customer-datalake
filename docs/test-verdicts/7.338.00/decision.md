---
item: 7.338.00
change: kind feature -> fix
proposed_by: voc-mp-e/author
reviewer: 
sha: 
tree: 
---

## Reasons

Fixes only, each a defect a commit review of 7.324.00 to 7.330.00 found and deferred: a workspace project delete's registry mark took its own clock in a race of two first runs (now the start its fence kept), and a delete that marked the registry and then could not write its audit row left that state unlogged; the synth's advice on a transient read failure put a grant before a retry; an erasure's record of an ask said deleted_at for a de-identification; the source id asks, the partition of those records, could be taken by a new source profile or scraper (refused now, as csv_upload and json_upload are; a stored one keeps working); the dev mock answered a non-member platform admin a workspace's projects the server refuses. No new route, page, setting or resource. Each behaviour change is pinned by a unit test red on the base at its own assertion (registered with this item); the mock's by node's test runner.
