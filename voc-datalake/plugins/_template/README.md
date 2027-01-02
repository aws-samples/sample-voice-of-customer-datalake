# Plugin Template

This is a template for creating new VoC data source plugins.

## Quick Start

The full walkthrough is [docs/getting-started-plugins.md](../../../docs/getting-started-plugins.md).

1. Copy this folder to `plugins/{your_source_id}/` (the folder name is the manifest `id`)
2. Update `manifest.json` with your source details, `secrets` and any capability (below)
3. Implement `fetch_new_items()` in `ingestor/handler.py`, then run `npm run validate:plugins`
4. Set `"pluginStatus": {"your_source_id": true}` in `voc-datalake/cdk.context.json`
5. Add the plugin's translated name and description (`pluginCopy.*` in all nine
   `frontend/public/locales/*/settings.json`, and `PLUGIN_COPY_KEYS` in
   `frontend/src/plugins/pluginCopy.ts`) and its Lambda memory in `lib/sizing/policy.ts`
6. Run `npm run generate:config`, then deploy with `npm run deploy:infra` and `npm run deploy:frontend`

## Folder Structure

```
plugins/your_source/
├── manifest.json      # Plugin configuration (required)
├── ingestor/          # Polling Lambda (optional)
│   └── handler.py
├── webhook/           # Webhook Lambda (optional)
│   └── handler.py
└── README.md          # Documentation (optional)
```

## Manifest Fields

| Field | Required | Description |
|-------|----------|-------------|
| `id` | Yes | Unique identifier (lowercase, underscores) |
| `name` | Yes | Display name in UI |
| `icon` | Yes | Icon word mapped to a lucide icon (`Web`, `iOS`, `Android`, `GitHub`, `Package`, `Synthetic`, `Plugin`); never an emoji |
| `description` | No | Short description |
| `category` | No | One of: reviews, social, import, search, scraper, synthetic |
| `infrastructure` | Yes | AWS resources to deploy |
| `config` | No | Configuration fields for the settings card (default none) |
| `webhooks` | No | Webhook endpoints to display |
| `setup` | No | Setup instructions |
| `secrets` | Yes in practice | The bare keys your code reads. The schema allows none, but `test_plugin_secret_isolation.py` fails a plugin without one, and its Lambda cannot start |
| `capabilities` | No | What the platform does differently for this source (below) |
| `version` | No | Semver version |

## Infrastructure Options

### Ingestor (Polling)

```json
"ingestor": {
  "enabled": true,
  "schedule": "rate(15 minutes)",
  "timeout": 120,
  "memory": 256
}
```

### Webhook

The routes are `POST /webhooks/<id>` and a workspace's `POST /webhooks/<id>/{ws}`, built from the
plugin id. `path` must be a safe path but does not choose the route.

```json
"webhook": {
  "enabled": true,
  "path": "/webhooks/your_source",
  "methods": ["POST"],
  "signatureHeader": "X-Signature",
  "signatureMethod": "hmac_sha256"
}
```

### S3 Trigger

```json
"s3Trigger": {
  "enabled": true,
  "suffixes": [".csv", ".json"]
}
```

## Capabilities

The platform never branches on a plugin id: a source that needs different handling declares it.
Every flag defaults to off, and a misspelt `capabilities` key fails `npm run validate:plugins`.

| Where | Flag | Effect |
|-------|------|--------|
| `capabilities` | `updatesItems` | The source re-sends an item when it changes; the processor refreshes the stored item in place (records must carry `issue_attributes`) instead of skipping it as a duplicate |
| `infrastructure.ingestor` | `jobNotices` | A run the API started tells its starter when it ends (a dedicated role; docs/realtime.md) |
| `infrastructure.ingestor` | `bedrock` / `browser` | A dedicated role with a Claude-only Bedrock grant / the AgentCore managed browser |
| `infrastructure.ingestor` | `webSearch` | A dedicated role that may read a page through Amazon Bedrock web search and AgentCore Web Search (docs/web-reviews.md) |
| `infrastructure.webhook` | `memory` | The webhook receiver's MemorySize (128–1024, default 256) |

## Message Format

Your `fetch_new_items()` should yield items with these fields:

```python
{
    "id": "unique_id",           # Required
    "text": "Feedback content",  # Required
    "created_at": "ISO8601",     # Recommended (missing: the ingestion time)
    "rating": 4.5,               # Optional (1-10)
    "url": "https://...",        # Optional
    "channel": "review",         # Optional
    "author": "Name",            # Optional
    "title": "Title",            # Optional
}
```

`url` must be an `http://` or `https://` link. The processing queue's schema
(`lambda/shared/ingest_schemas.py`) trims surrounding whitespace, but refuses a
link that still contains a control character (CR, LF, tab, NUL, DEL, C1 such as
NEL), an invisible format character (zero-width space, bidi override) or a Unicode
line/paragraph separator, and so
dead-letters the whole item: emit clean links rather than relying on cleanup.
Percent-encoded characters such as `%0A` are fine. The processor reads `url`
(stored as the item's `source_url`), so put the review's link there.

## Testing Locally

Write pytest files in `plugins/your_source/test/` and run them from `voc-datalake/` with
`.venv/bin/python -m pytest plugins/your_source -q --no-cov`. The ingestor needs a scope and
patched AWS clients: see Step 4 of
[docs/getting-started-plugins.md](../../../docs/getting-started-plugins.md#step-4-test-it-locally).

## Security Notes

- Never hardcode secrets in your code
- Use `self.secrets.get("key")` to access credentials
- Deployment-wide runs read the shared Secrets Manager secret; a run in a workspace reads that
  workspace's SSM parameter for the plugin (`/voc/ws/{ws}/credentials/{plugin}`)
- The `<id>_` prefix keeps a plugin to its own keys by code only: every ingestor role can read the
  whole shared secret, so review a third-party plugin before you enable it
