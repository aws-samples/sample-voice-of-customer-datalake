# Moving projects between deployments

Two operator scripts copy research projects from one deployment to another: a demo to
production, one region to another, or a prefixed copy to its sibling in the same account.
They run on your machine with your own AWS credentials. No API route or Lambda is involved,
and nothing is sent anywhere except the two deployments you name. The scripts are based on a
contribution by @aws-bryan.

The export reads the **deployment's** projects only, the ones outside any workspace; it never reads a workspace's
project (`remap.deployment_only`, `scripts/project_bundle/remap.py`). To move a workspace's data, use the workspace
export ([multi-workspace.md](multi-workspace.md)).

The import writes into the target's own scope, or into one workspace with `--workspace`. Which one is decided by the
target, before anything is read from the bundle's projects: a deployment with the projects switch on
(`-c workspacesNative`, on by default for a new deployment, [deployment.md](deployment.md#workspacesnative)) keeps its
projects in workspaces and its app shows none outside one, so an import there needs `--workspace`
([Into a workspace](#into-a-workspace)).

## Before you start

- AWS credentials for the source deployment (to export) and the target deployment (to import).
  The scripts use boto3's normal credential chain: `AWS_PROFILE`, environment variables or SSO.
  Nothing is hard-coded to an account, region or profile.
- The deployment prefix (the `-c deploymentPrefix` value; leave `--prefix` out for an
  unprefixed deployment) and the region. The scripts read the table, bucket and user-pool
  names from `<prefix>-VocCoreStack`'s outputs, and the API URL from `<prefix>-VocApiStack`.
- Run from `voc-datalake/` with the repo's virtualenv (`.venv/bin/python`). Plain export and
  import need only Python 3.12, boto3 and the standard-library modules of `lambda/shared`. `--new-ids` and
  `--workspace` also import the platform's helpers from `lambda/shared`, which need the virtualenv.

Permissions: the export reads the projects and aggregates tables (`Query`, `Scan`, `GetItem`),
the raw bucket (`ListBucket`, `GetObject`) and CloudFormation `DescribeStacks`. The import also
writes those tables (`PutItem`, `BatchWriteItem`, and with `--workspace` `TransactWriteItems`) and the bucket
(`PutObject`), calls Cognito `ListUsers` on the target user pool, and reads the SSM parameter
`/[<prefix>-]voc/projects/workspaces-native` (`GetParameter`). With `--workspace` it also reads the core stack's
resources (CloudFormation `ListStackResources`, for the voc-workspaces table, which has no output) and that table
(`GetItem`), and puts each pin form's lookup row there (`PutItem`). Both need KMS decrypt / encrypt on the
deployment's key.

## Export

```bash
cd voc-datalake
.venv/bin/python scripts/project-export.py --prefix demo --region us-east-1 \
  --out ~/voc-bundles/example-air-checkout --project proj_20260101000000_aaaa1111
```

Repeat `--project` for several projects, or pass `--all` for every live project (deleted
projects and verification fixtures are skipped). `--out` must be a new or empty directory. A
project that does not exist or is deleted stops the export before anything is written.

The bundle's `manifest.json` lists one summary per project: its id, name, owner and members,
`rows`, `objects`, `skipped_credentials`, and `document_sections`, the number of documents in
each section of the project's documents list ([prototype-builder.md → Part 4](prototype-builder.md#part-4-documents-in-sections)),
always all four keys, zeros included:

```json
"document_sections": {"prd": 1, "prfaq": 1, "prototypes": 2, "documents": 3}
```

The counts are worked out from each document's type on export and are only a summary: the
rows themselves are exported as stored, nothing is added to them, and the import does not read
the counts.

## Import

Preview first. `--dry-run` resolves every owner and member and prints the rows and objects it
would write, per project, without writing anything:

```bash
.venv/bin/python scripts/project-import.py --prefix prod --region eu-west-1 \
  --bundle ~/voc-bundles/example-air-checkout --dry-run
```

Then run the same command without `--dry-run`.

| Option | Effect |
|---|---|
| `--owner-email <email>` | Owner on the target when the project owner's email is not in the target user pool (with `--workspace`: or is not an editor or admin of the workspace). |
| `--new-ids` | Give the project and its personas, documents, comment series and pin forms new ids. Use it when the project id already exists on the target, for example to import a second copy into the deployment it came from. |
| `--workspace <id or slug>` | Import into this workspace ([Into a workspace](#into-a-workspace)). Required on a deployment on workspaces, refused on one that is not. |
| `--dry-run` | Print the plan and write nothing. |

Every project is planned before anything is written. The import is refused, and nothing is
written, when:

- the target is on workspaces (its SSM parameter `/[<prefix>-]voc/projects/workspaces-native` is `"true"`) and
  `--workspace` is not given, or it is not on workspaces and `--workspace` is given, or the parameter holds another
  value or cannot be read;
- `--workspace` names a workspace that does not exist on the target or is not active;
- the project id already exists on the target (a deleted project's tombstone counts; in a workspace, also an id
  another workspace claimed) and `--new-ids` is not given;
- the owner's email matches no single user in the target pool (with `--workspace`: no editor or admin of the
  workspace) and `--owner-email` is not given, or `--owner-email` does not match one either;
- with `--workspace`, a row or object of the bundle is none of the project's kinds listed under
  [What is carried](#what-is-carried);
- the bundle is not a `voc-project-bundle`, is a newer version than the script reads, or names
  an object path outside the bundle directory.

Without `--workspace`, writes go in this order: the project's row in the deployment's project registry (`PROJECT_IDS`)
and a row for each copied comment series (`COMMENT_SERIES_IDS`), each put only if absent (so
that an erasure by email finds them), then S3 objects, pin forms and pins, the
project's other rows, and finally META with a condition. A failed import therefore never shows
as a project in the target's list. It can leave those registry rows behind, which is harmless:
a walk reads an empty partition as nothing, and a retry puts them only if absent. To retry,
delete the partial rows or run again with `--new-ids`.

Import only with this release's scripts: a checkout of 7.09.05 or earlier lists neither the project nor
its comment series, so once the review registries' marker is there an erasure by email misses
the imported project whole (its META, personas and product documents, live or deleted) and its
series' threads (the retention worker's registries check notices a live imported
project missing from the registry: an erasure by email fails by name and the other runs owe their
lineage marks; it cannot see the project's review links, its series or a deleted project). If you
must import from such a checkout, run
`.venv/bin/python scripts/projects/backfill_review_registries.py --unmark` from `voc-datalake/`
first, then the backfill again (a dry run, then `--apply`) after the import; in between, erasures by
email fail by name. The import refuses a project id of the verification fixture's reserved shape
(`proj_vf_` and 24 hex, which the registries check passes as the fixture's) unless `--new-ids`
gives it a new id. A bundle holds the reviewers'
and members' addresses and no erasure reaches it, so delete a bundle once it is imported.

### Into a workspace

On a deployment on workspaces, name the workspace by its id (`ws_…`) or its slug:

```bash
.venv/bin/python scripts/project-import.py --prefix prod --region eu-west-1 \
  --bundle ~/voc-bundles/example-air-checkout --workspace example-air --dry-run
```

The slug resolves to the workspace as the platform's own routes resolve it (the slug guard, then the workspace's
record, `lambda/shared/workspace_routing.py`), and the workspace must be active.

- **People.** The owner must be an editor or admin of the workspace (a viewer cannot make a project there), found by
  email in the target pool and then by their membership row. Each member must be a member of the workspace, in any
  role; one who is not is removed from the project and reported, as a member missing from the pool is.
- **Keys.** Every row, registry row and object is written with the workspace's keys, built by the platform's
  own helpers (`lambda/shared/project_keys.py`, `prototype_pins.py`, `avatar.py`, `prototypes.py`): rows under
  `WS#{ws}#…`, objects under `ws/{ws}/`. Rows that name an object (an avatar URI, a product document's keys) are
  rewritten to name its new key. A legacy avatar stored flat (`avatars/{persona}.png`) goes into its persona's folder.
- **Pin forms.** Each prototype's pin form gets the id a version made in the workspace gets, and its prototype row
  names it. The pin URL inside the HTML and the `pin-submit-url` metadata follow, and the form's lookup row in
  voc-workspaces (`FORM#{id}`) lets the public submit find it.
- **Writes**, in this order: the project id's claim (`PROJECT_ID#{id}`) and its row in the workspace's registry
  (`WS#{ws}#PROJECT_IDS`) in one transaction, then each copied comment series listed in the project's own partition,
  then the pin forms' lookup rows, then objects, pin forms and pins, the other rows, and META last with a
  condition. Every row goes through the workspace layer (`lambda/shared/ws_repo.py` `ws_table`), so a key outside the
  workspace is refused before DynamoDB. A retry after a stopped import keeps the claim and registry row it already
  wrote.

## What is carried

| Data | Where | Notes |
|---|---|---|
| The project (META), personas, PR/FAQs, PRDs, prototypes, custom and research documents, decision records, product-doc rows, the product context and its product proposals | projects table, `PROJECT#{id}` | The whole partition, but the product extract's lock (`PRODUCT_EXTRACT`, a running extract's), meaningless on another deployment. A proposal (`PRODUCT_PROPOSAL#…`) keeps its proposed fields, citations, review marks and the model that made it; its `created_by` and the context's `field_meta` subs are remapped as every sub is. |
| Document version counters and allocations | projects table, `DOCUMENT_VERSIONS#PROJECT#{id}` | Version numbers continue where they were. |
| Comment threads and replies | projects table, `DCOMMENTS#{id}#{series}` / `C#…` | |
| Prototype pin forms and pins | aggregates table, `FEEDBACK_FORM` / `FORM#pf_…`, `PINS#{form}` | |
| Prototype HTML, uploaded product docs, persona avatars | raw bucket, `prototypes/{id}/` (not its `drafts/`), `projects/{id}/product_docs/`, `avatars/…` | Content type, cache control and metadata are kept. |

References are rewritten on the way in:

- **People.** A Cognito sub exists only in its own user pool. The import looks up the owner and
  each member in the target pool by email and replaces their subs everywhere in the project's
  rows. A member who is not in the target pool is removed from the project and reported.
- **The bucket.** `s3://<source bucket>/…` URIs (persona avatars) name the target bucket.
- **The API.** A prototype's pin widget posts to its deployment's API. The `pin-submit-url`
  metadata and the URL inside the HTML are pointed at the target API. When the target's API
  stack cannot be read, the metadata is dropped, and pins still work inside the app's
  prototype viewer.
- **Ids** (`--new-ids` only). The new ids follow the platform's own derivations, so a
  versioned document id, a comment series id and a pin form id are what the platform would
  compute for the new project.

## What is not carried

- **Review links** (`DOCSHARE#…`, the series' `SHARE` row, reviewer rate counters) and **MCP
  tokens**. These are credentials. Create new review links on the target.
- **Jobs** (the jobs table): progress rows for runs that already finished, with a TTL.
- **Prototype drafts** (`prototypes/{id}/drafts/`, [prototype-builder.md](prototype-builder.md), part 2):
  a draft lives as long as its job, so on the target nothing could open or apply it.
- **The agent that created a project** (`created_by_agent`): agents belong to their deployment.
- Feedback, participant lists and project links, Prioritization rows, and agents: they
  reference the source deployment's own data and people.
