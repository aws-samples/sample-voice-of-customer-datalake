---
item: 7.169.00
change: exemption e2e no-user-flow 38b39b9e279a
proposed_by: voc-mp-c/author
reviewer: voc-eval/66
sha: 38d1567e9
tree: e65c0903918b743ff05d1e294aecaf230451adb0
---

## Reasons

(The first review, voc-eval/36 at 73c55ea39, below; then voc-eval/66's after-carry review.)

I checked the staged change (tree c1ff8004, on 81202f1ea). The only product change is one key in
voc-datalake/lambda/shared/product_proposals.py `proposal_dto`: `'prompt_version': row.get('prompt_version')`, in the
answer of `GET /projects/{id}/product-proposals/latest`, which MCP's `product_get` answers as is (docs/mcp.md's row
says so). The rest is the route test, the docs row, the versions, the baseline's hashes and this item's registry entry.

The value is already stored: the extract writes `prompt_version: PROMPT_VERSION` on every proposal row it puts
(shared/product_extract.py), so nothing new is written and a row from before simply answers null. No page reads it:
the web app's source (voc-datalake/frontend/src) has no reader of a proposal's `prompt_version` (the only
`prompt_version` there is the reprocess panel's, another API), so nothing a person sees or does changes, and there is
no user flow for an end-to-end test to drive. The API answer itself is covered by the route test, through the real
handler. An `e2e no-user-flow` exemption is the right record, and its reason describes the change accurately.

**After-carry review, voc-eval/66 at 38d1567e9 (tree e65c0903, voc-lead's staged carry onto 7.168.00).** The staged
product change against 38d1567e9 is still the one key in `proposal_dto` (`'prompt_version': row.get('prompt_version')`)
and its docstring; besides it, only the docstring of shared/mcp_global_tools_product.py's `product_get` (it now says the
answer names the prompt version) and test_mcp_product_tools.py's assertion of that field. The web app's source still
has no reader of a proposal's `prompt_version` (the one in frontend/src is a prototype feedback test's `llm_metadata`),
so there is still no user flow for an end-to-end test. The route test was judged again on this tree: with
`prompt_version` answered as None, red at its assertion (`(200, None) == (200, 'product-extract@3')`), green 3/3. The
exemption still describes the change accurately.
