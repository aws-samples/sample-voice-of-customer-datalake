---
item: 7.620.00
change: exemption e2e no-user-flow e89561ba94b4
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: f4e0c9ce3
tree: b8f070d43c753a7af2898e05808b7bf7613ad676
---

## Reasons

Agreed. 7.620.00's new 400s answer only a request no screen or flow of the app can build. I read each sender of the lists and the filters they refuse:

- The document wizard (pages/ProjectDetail/useProjectData.ts) sends `feedback_sources` and `feedback_categories` from its context picker, which offers the deployment's configured categories (at most 50, shared/category_config.py MAX_CATEGORIES) and its sources: under MAX_SELECTION_ENTRIES (100) and MAX_SELECTION_ENTRY_CHARS (256).
- The assistant's approved document jobs (assistant/approvals/executors.ts) send `args.sources` (or none) and no categories. Those args pass the stream's own tool schema first (tools/client/define.ts `sourceListSchema`: at most 20 entries of at most 256 characters), so a model's call cannot reach the caps either.
- The AI-draft assists (api/projectsApi.ts) send `filters` typed as an optional `AiDraftFilters` object: an object or none, never the falsy non-object (`[]`, `""`, `0`, `false`) 7.620.00 now refuses.

The refusals and the jobs' reads are held at the unit layer by the tests registered under 7.620.00; the test-only change (no unit test sends a request to AWS) has no user flow at all.

Judged on voc-mp-work's HEAD f4e0c9ce3 with 7.620.00's hand-overs applied, unstaged (voc-lead's 19:29).
