---
item: 7.193.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-e/author
reviewer: voc-eval/99
sha: 53b496ea7
tree: 5fa9bcb7ac01ce2fdf13f83dc6d79c00b9e99bf4
---

## Reasons

Tooling only: an opt-in, read-only sampler for scripts/validate.sh (VALIDATE_SAMPLE=1, off by default) that records memory, swap, live vitest workers and the load into the run's samples.tsv. No product, route, data or stack change; no validate step or result changes.

Reviewed again on the carry onto 7.192.00 (53b496ea7): the sampler, its tests and validate.sh's start and stop blocks are b679fe041's line for line. The one other difference is validate.sh's scheduling line, merged to list all three test files (feature-gate-step, mock-e2e, validate-sampler). The baseline moves only its template hashes. So the first review holds.
