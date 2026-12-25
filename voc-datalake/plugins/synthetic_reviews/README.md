# Synthetic Data Review Generator

Generates realistic **synthetic** customer reviews with Amazon Bedrock (Claude Sonnet) and
ingests them through the normal VoC processing pipeline, tagged as synthetic data.

Use it to seed demos, test dashboards/alerts, or model how feedback flows through the platform
without needing real customer data.

## What it does

1. You provide context about your company, product, target customer, the focus areas to cover,
   how many reviews to generate, the sentiment mix, and the language.
2. On **Generate**, the plugin Lambda calls Bedrock to produce that many distinct reviews
   (in batches of 10), then sends each through the standard pipeline (S3 raw → SQS → processor).
   The reviews' dates are spread over a recent window.
3. The processor enriches them exactly like real feedback (sentiment, category, persona), so they
   appear in the dashboard, clearly marked as synthetic.

The model is the one `shared/converse.py` resolves for its `default` surface (Claude Sonnet 5.5
unless an override applies).

## How items are tagged as synthetic

- `source_platform = "synthetic_reviews"`: a distinct, filterable source.
- `metadata.is_synthetic = true` plus `generator`, `generator_model`, and `focus_area`.

You can filter synthetic data in/out anywhere the source is selectable.

## Configuration

| Field | Required | Notes |
|-------|----------|-------|
| Company / Brand Name | yes | Makes generated reviews sound realistic |
| Product / Service Name | yes | |
| Product Description | no | Improves relevance |
| Target Customer / Persona | no | Shapes voice and concerns |
| Focus Areas | no | Comma-separated topics (e.g. `delivery, pricing, support`), at most 12 |
| Number of Reviews | no | 1–150 per run (default 10) |
| Sentiment Mix | no | balanced / mostly positive / mostly negative / polarized |
| Review Language | no | en, de, es, fr |

For a deployment-wide run the configuration is stored in the shared Secrets Manager secret under
the `synthetic_reviews_` prefix. In a workspace it is that workspace's own credentials parameter
for the plugin (`/voc/ws/{ws}/credentials/synthetic_reviews`).

## How it runs

On demand only: there is **no schedule**. An administrator starts it with **Generate** on its card
in the "Synthetic Data" section of the Data sources page (`/scrapers`), or calls
`POST /sources/synthetic_reviews/run` (admin-only), which async-invokes the ingestor Lambda.

## Bedrock access (least privilege)

This plugin declares `infrastructure.ingestor.bedrock: true` in its manifest. The platform gives
*this* Lambda a **dedicated** IAM role with `bedrock:InvokeModel` on the allowlisted Claude models
only. The shared plugin role is left unchanged, so no other plugin gains Bedrock access.

## Enable / disable

Set `pluginStatus.synthetic_reviews` in `cdk.context.json` (on in the committed file), run
`npm run generate:config`, and deploy.
