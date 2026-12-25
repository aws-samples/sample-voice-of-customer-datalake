# Dimensions, tags and channels

Categories answer "what is this feedback about". **Dimensions** answer "where does it
come from": which product, which module, which kind of user (customer or partner), or any
other axis an admin defines. **Tags** are free labels. **Channel** is the sub-source a
record already names (for example `email` or `chat` inside one CSV import). You can filter
feedback, metrics, the AI assistant and the MCP server by all three.

## The model

An admin defines up to 10 dimensions in **Administration → Taxonomy → Dimensions** (`/admin/taxonomy/dimensions`). The definitions are
stored in `voc-aggregates` as `pk=SETTINGS#dimensions, sk=config`:

```json
{
  "dimensions": [
    {"key": "product", "label": "Product", "infer": true,
     "values": [{"name": "app"}, {"name": "web"}]},
    {"key": "module", "label": "Module", "parent": "product", "infer": true,
     "values": [{"name": "billing", "parent_value": "app"}, {"name": "checkout", "parent_value": "web"}]},
    {"key": "user_type", "label": "User type", "infer": false,
     "values": [{"name": "customer"}, {"name": "partner"}]}
  ],
  "updated_at": "…", "updated_by": "…"
}
```

| Rule | Limit |
|---|---|
| Dimensions | ≤ 10 |
| `key` | `^[a-z][a-z0-9_]{0,31}$`, unique. Must not be a reserved name: `category`, `subcategory`, `source`, `channel`, `tag`, `tags`, `sentiment`, `urgency`, `days`, `limit`, `offset`, `q` |
| `label` / `description` | ≤ 64 / ≤ 300 characters |
| Values per dimension | ≤ 200. A value `name` matches `^[^\s#,:]{1,64}$` and is unique within its dimension |
| `parent` | Another dimension that has no parent of its own (one level of nesting) |
| `parent_value` | Must name a value of the parent dimension |
| `infer` | Default `true`. The model may fill this dimension in when nothing else sets it |

Validation lives in `lambda/shared/dimension_config.py`.

**In a workspace** (`X-Workspace-Id`): the workspace has its own definitions, `WS#{ws}#SETTINGS#dimensions`, edited on
its **Workspace settings** page (`/workspace-settings`; Administration → Taxonomy → Dimensions always edits the
deployment's). Any member reads them, its admins write them, and until it saves some it has only the built-in
`feedback_type`; it never reads the deployment's ([multi-workspace.md](multi-workspace.md)).

### Feedback type (built in)

Every deployment has one dimension it did not configure: **`feedback_type`**, what kind of
feedback a review is (`lambda/shared/feedback_types.py`). It needs no setup, has no deploy flag
and cannot be edited or removed. It is not stored in `SETTINGS#dimensions`: every read of the
config puts it first, `GET /settings/dimensions` lists it with `builtin: true`, and a `PUT` that
sends it back (or a stored legacy `feedback_type` from the email inbox) is ignored. It does not
count against the 10 dimensions, and an admin cannot create another dimension with its key.

One primary type per review:

| Value | Covers |
|---|---|
| `bug` | Something is broken or wrong: an error, a crash, wrong data |
| `service_failure` | The service did not deliver: an outage, a failed delivery or payment, cannot log in |
| `feature_request` | Asks for something new or for a change |
| `usability` | Works, but is confusing or hard to use |
| `performance` | Works, but is slow (a crash is a bug) |
| `pricing_billing` | Prices, fees, charges, refunds, invoices |
| `support_experience` | How customer support or staff handled the customer |
| `praise` | Positive feedback with no problem to fix |
| `question` | Asks how something works |
| `other` | None of the above |

- **New reviews, every source** (Radar reviews too): the enrichment model fills it in the SAME call
  that categorises the review, so there is no extra model call (the answer grows by about 20
  output tokens). It follows the normal order below, so a CSV column, a source profile default,
  an email alias or a manual edit (`PUT /feedback/{id}/dimensions`) wins over the model.
- **Reviews stored before the type existed** have no type until an admin runs **Administration → Taxonomy → Dimensions → Classify review types** (the reprocess job, `mode: dimensions`, all
  time, manual values kept). It shows how many reviews are not typed yet, costs one
  enrichment-model call per stored review (typed ones are re-checked too, up to 50,000 per run)
  and never starts by itself.
- **Labels**: the SPA shows the values translated (`common.json` → `feedbackTypes.<value>`,
  `feedbackTypeDescriptions.<value>`); the API stores and filters on the value names
  (`dims=feedback_type:bug`).
- The Problems page's default "Problems only" set is `bug`, `service_failure`, `performance`,
  `usability`, `pricing_billing`, `support_experience` (`PROBLEM_TYPES`). Problem Analysis and
  Categories filter by type with the same pills (`types` in the URL, sent as
  `dims=feedback_type:a|b|~unset`); on Categories the type is not one of the dimension selects.

## Where a value comes from

Each feedback item stores `dimensions: {key: value}` and records where every value came
from in `dimension_sources: {key: origin}`. The processor resolves each key separately, and
the first source in this list that supplies a value wins:

| Order | Origin | Where the value comes from |
|---|---|---|
| 1 | `source` | The ingested message: a CSV column mapped to `dimension:<key>`, a JSON upload's `dimensions`, a form embed's `dimensions` option. Then, for keys still unset, the message's `metadata` (then `metadata.custom_fields`, then a feedback form's hidden fields, `metadata.form_hidden`: [feedback-forms.md](feedback-forms.md#hidden-fields)) entries whose key equals a configured dimension key and whose value is allowed — so an unmapped CSV column named `product` feeds the `product` dimension. Explicit `dimensions` win over metadata |
| 2 | `profile` | The source profile's `dimension_defaults` (see [source-policies.md](source-policies.md)) |
| 3 | `category` | The category's `product`, when a dimension keyed `product` exists and that value is allowed |
| 4 | `ai` | The model's output, only for dimensions with `infer: true` |

Two later writers also set origins: `manual` (an edit through `PUT /feedback/{id}/dimensions`)
and `reprocess` (`POST /settings/categories/reprocess` with `mode: 'dimensions'`). A
reprocess re-infers AI dimensions only. It never overwrites a key whose origin is `source`,
`profile` or `manual`.

Every candidate goes through `resolve_dimensions`, which drops unknown keys and disallowed
values, and drops a child value whose `parent_value` does not match the resolved parent.

**Tags** on an item are the union of the message's tags and the profile's tags, at most 20.
Each tag is ≤ 64 characters with no `#`, `,` or `:`, de-duplicated, and keeps its case.
**Stored tag counters are lower-cased**, so `VIP` and `vip` count as one tag.

**Channel** is the item's `source_channel`. A CSV column named `source` or `source_channel`
still maps to it automatically.

## Filters

Every list, search, urgent and entities route, and every `/metrics/*` view (`summary`,
`sentiment`, `categories`, `sources`, `personas`, `dimensions`, `github`), takes these
filters, next to `source` (`/metrics/github` is GitHub Issues only and ignores `source`):

| Parameter | Matches |
|---|---|
| `channel=<source_channel>` | Exact match |
| `tag=<tag>` | Item `tags` contains it, ignoring case |
| `dims=<key>:<value>[,<key>:<value>…]` | Every pair must match (AND), ≤ 10 pairs. A malformed value answers 400. `<key>:<a>\|<b>` accepts either value (OR within a key), and the choice `~unset` accepts an item with no value for the key (Problem Analysis' type filter: `feedback_type:bug\|service_failure\|~unset`) |
| `source`, `category`, `subcategory`, `sentiment`, `usefulness` | One value, or a comma list meaning any of them (`source=web,app`). `usefulness` is the stored band (`low`, `medium`, `high`); `unrated` matches a review without one. See [categories.md → Filtering by several values](categories.md#filtering-by-several-values) |

`source` is pushed down to DynamoDB (`=` for one source, `IN` for several, see [docs/categories.md](categories.md)). The others are post-query filters: like `sentiment`, they force the item-scan path.

`channel` is read through its own index, `gsi5-by-channel`: the item scan
reads only the channel's rows, slim, so a channel answers exactly however big the day it was
imported on (up to 100,000 reviews in the window; past that, or past the 20 s walk budget, the
answer is marked partial). The feedback list fetches its page's full reviews by key. Release
watch with `q=` (it matches review text) and search keep the day walk, with the channel pushed
into the DynamoDB filter. `tag` and `dims` match ignoring case, which DynamoDB cannot, so they
are applied after the read. A deployment whose table does not have the index yet falls back to
the day walk.

## API

| Method | Path | Notes |
|---|---|---|
| GET | `/settings/dimensions` | `{dimensions, updated_at}`. Any signed-in user |
| PUT | `/settings/dimensions` | Admin (in a workspace, its admins). Body `{dimensions}` → `{success: true, dimensions}`; 400 when invalid |
| PUT | `/feedback/{id}/dimensions` | Body `{dimensions?: {key: value\|null}, tags?: [str]}`. Sets origin `manual`; `null` removes the key. 400 unknown key or value, 404 not visible, 409 concurrent change |
| GET | `/metrics/dimensions?key=<dim>` | Also takes `days`, `date_basis`, `source`, `channel`, `dims`, `tag`. Returns `{key, period_days, is_partial, values: {<value>: {count, positive, negative, neutral, mixed}}, unassigned}` |
| GET | `/feedback/entities` | Adds `channels: {ch: n}`, `tags: {tag: n}` (top 50) and `dimensions: {key: {value: n}}` **inside `entities`**, next to `sources` |
| POST | `/settings/categories/reprocess` | `mode: 'dimensions'` re-infers AI dimensions only |

The aggregator also keeps a daily per-channel counter, `METRIC#daily_channel#<channel>`
(metric_type `channel`), next to the per-source one.

## Setting values at ingestion

- **CSV upload** (`POST /scrapers/manual/csv-upload`, admin-only):
  - `column_map: {<header>: <target>}`, where a target is `text`, `id`, `rating`, `date`,
    `author`, `title`, `url`, `channel`, `tags`, `metadata`, `ignore` or `dimension:<key>`.
    The import wizard sends `mapping: {<header>: <kind> | dimension:<key>}` instead
    ([import-wizard.md](import-wizard.md)).
  - A `tags` column is split on commas or semicolons.
  - Headers that are neither mapped nor auto-detected go to `metadata`. Nothing is dropped
    silently.
- **JSON upload**: items accept `dimensions` and `tags`; the body accepts `source_id`.
- **Feedback forms and scrapers**: the config takes `dimension_defaults` and `tags`. A form
  embed can also pass a `dimensions` object, but only for keys the form has no
  `dimension_defaults` for: the form's own defaults win (the embed is public page code).

## AI assistant and MCP

- **Assistant:**
  - `list_dimensions` reads the definitions.
  - `search_feedback`, `list_feedback`, `get_urgent_feedback` and `get_entities` take
    `channel`, `tag` and `dims` (an object, `{"product": "app"}`).
  - `get_metrics` takes `metric: "dimensions"` with a `key`, and applies `source` and the
    same filters to every metric (`github` takes the filters but not `source`).
- **MCP** ([mcp.md](mcp.md)): `feedback_list_dimensions` reads the definitions. `feedback_search` and
  `feedback_get_metrics` take `source`, `channel`, `tag` and `dims` (on every metrics view), and
  `feedback_get_metrics` has `view: "dimensions"` with a `key`.
