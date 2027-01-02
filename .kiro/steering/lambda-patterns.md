---
inclusion: fileMatch
fileMatchPattern: "lambda/**/*.py"
---

# Lambda Function Patterns

This guide applies when working with Python Lambda functions in this project.

## Required Imports

All Lambda handlers use AWS Lambda Powertools through the shared instances in `lambda/shared/logging.py` (one
`Logger`, one `Tracer`, one `Metrics` with the namespace from `POWERTOOLS_METRICS_NAMESPACE`, default `VoC`):

```python
from shared.logging import logger, metrics, tracer
```

## Handler Decorator Order

Every Python Lambda logs one `invocation_cost` line per invocation (`lambda/shared/invocation_cost.py`, the CPU signal
the sizing policy reads). The shared wrappers apply the decorators for you: `shared.api.api_handler` for API handlers,
`shared.batch.batch_lambda_handler` for SQS and DynamoDB Streams consumers. Anything else applies them in this order:

```python
from shared.invocation_cost import measure_invocation_cost

@logger.inject_lambda_context
@tracer.capture_lambda_handler
@metrics.log_metrics(capture_cold_start_metric=True)
@measure_invocation_cost
def lambda_handler(event, context):
    pass
```

## Ingestor Pattern

All ingestors inherit from `BaseIngestor` (`plugins/_shared/base_ingestor.py`); start from `plugins/_template/`.
The run takes its workspace scope (None: deployment-wide), and `run_in_workspace` runs an event naming a workspace
in it and fans the scheduled tick out to the workspaces that enabled the plugin:

```python
import os
import sys
from collections.abc import Generator

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _shared.base_ingestor import BaseIngestor, logger, metrics, run_in_workspace, tracer
from shared.invocation_cost import measure_invocation_cost
from shared.ws_repo import WorkspaceScope


class MyIngestor(BaseIngestor):
    def __init__(self, scope: WorkspaceScope | None, execution_id: str | None = None):
        super().__init__(scope, execution_id=execution_id)  # never set execution_id after construction
        # Secrets by their BARE name (the `<plugin_id>_` prefix is stripped); declare each in manifest.json
        self.api_key = self.secrets.get('api_key', '')

    def fetch_new_items(self) -> Generator[dict, None, None]:
        """Yield normalized items, one at a time."""
        last_id = self.get_watermark('last_id')  # incremental fetching
        for item in api_results:
            yield {
                'id': item['id'],
                'text': item['content'],
                'rating': item.get('stars'),        # optional, 1-5
                'created_at': item['timestamp'],    # ISO 8601
                'url': item.get('url'),             # optional
                'channel': 'review',                # optional
                'author': item.get('author_name'),  # optional
            }
        self.set_watermark('last_id', newest_id)


@logger.inject_lambda_context
@tracer.capture_lambda_handler
@metrics.log_metrics(capture_cold_start_metric=True)
@measure_invocation_cost
def lambda_handler(event, context):
    execution_id = event.get('execution_id') if isinstance(event, dict) else None
    return run_in_workspace(event, lambda scope: MyIngestor(scope, execution_id=execution_id).run())
```

## SQS Batch Processing

Use `batch_lambda_handler` (`lambda/shared/batch.py`). It runs Powertools' `process_partial_response`, so only the
records that raised are redelivered, applies the decorators above, and logs one `invocation_cost` line per batch:

```python
from aws_lambda_powertools.utilities.batch import BatchProcessor, EventType
from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord

from shared.batch import batch_lambda_handler

processor = BatchProcessor(event_type=EventType.SQS)

def record_handler(record: SQSRecord) -> dict:
    """Process a single SQS record."""
    body = json.loads(record.body)
    # Process the record
    return {"status": "success"}

lambda_handler = batch_lambda_handler(record_handler, processor)
```

`after_batch` runs once after every record (a cache version bump per batch, not per record), and `on_context` gets
the Lambda context before any record runs.

## DynamoDB Streams Processing

```python
from aws_lambda_powertools.utilities.batch import BatchProcessor, EventType
from aws_lambda_powertools.utilities.data_classes.dynamo_db_stream_event import DynamoDBRecord

from shared.batch import batch_lambda_handler

processor = BatchProcessor(event_type=EventType.DynamoDBStreams)

def record_handler(record: DynamoDBRecord) -> dict:
    if record.event_name != 'INSERT':
        return {"status": "skipped"}
    new_image = record.dynamodb.new_image
    # Process the new item
    return {"status": "success"}

lambda_handler = batch_lambda_handler(record_handler, processor)
```

## API Handler Pattern

Use `create_api_resolver()` and `api_handler` from `lambda/shared/api.py`. The resolver carries the CORS config, the
ETag / 304 answers, the shared exception handlers (`shared/exceptions.py`: `ValidationError` 400, `AuthorizationError`
403, `NotFoundError` 404, `ConflictError` 409, `ServiceError` 500 …) and the request middlewares:

```python
from shared.api import api_handler, create_api_resolver
from shared.exceptions import NotFoundError
from shared.logging import tracer

app = create_api_resolver()

@app.get("/items")
@tracer.capture_method
def list_items():
    params = app.current_event.query_string_parameters or {}
    # Query logic
    return {"items": [...]}

@app.get("/items/<item_id>")
@tracer.capture_method
def get_item(item_id: str):
    item = fetch_item(item_id)
    if not item:
        raise NotFoundError(f"Item {item_id} not found")
    return item

@app.post("/items")
@tracer.capture_method
def create_item():
    body = app.current_event.json_body
    # Create logic
    return {"id": new_id}

@api_handler
def lambda_handler(event, context):
    return app.resolve(event, context)
```

Every mutating route is classified in `lambda/api/test/test_route_admin_gates.py` (admin-only or open by decision);
an unclassified route fails that test.

## Error Handling

```python
try:
    result = external_api_call()
except requests.RequestException as e:
    logger.warning(f"API call failed: {e}")
    metrics.add_metric(name="APIErrors", unit="Count", value=1)
    # Decide: retry, skip, or raise
except Exception as e:
    logger.exception(f"Unexpected error: {e}")
    raise  # Let it go to DLQ
```

## Workspace-Scoped Data Access (multi-workspace)

Data-path keys inside a workspace are built only by the workspace layer, `lambda/shared/ws_repo.py` (a verified
`WorkspaceScope`, the key builders, `s3_key` for objects, `ws_table` for a table seen through the workspace); the
plugin ingestors and the feedback processor run on it when a message names a `workspace_id`. Its raw-access guard,
`lambda/shared/test/test_ws_raw_access.py`, fails on a new raw table call, getter reference, `.meta.client`, S3 write,
copy or delete, or unscoped key literal (`SOURCE#`, `raw/` …) outside the layer, per module and per kind. So build new
data code on the layer, or on the handles its module already has (a table passed into a function adds nothing). The
counts only shrink: don't raise one (a raise shows in the diff, and review refuses it); a module that moves to the
layer lowers its entry in the same change. A route that resolves the workspace gets
its two-workspace case in `CASES` of `lambda/api/test/cross_workspace_worlds.py`, and leaves
`cross_workspace_pending.py` (the routes behind the projects switch) if it was there; every route is in exactly one
table of `lambda/api/test/test_cross_workspace_routes.py` (its docstring has the rules).

## Environment Variables

Access via `os.environ` with defaults:

```python
TABLE_NAME = os.environ['TABLE_NAME']  # Required
LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')  # Optional with default
```
