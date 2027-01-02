"""
Shared logging, tracing, and metrics configuration for VoC Lambda functions.
Uses AWS Lambda Powertools for structured logging and observability.
"""

import warnings

from aws_lambda_powertools import Logger, Metrics, Tracer
from aws_lambda_powertools.metrics import MetricUnit, single_metric

from shared.model_pick import deployment_dimensions
from shared.tracing import deferred_xray_provider

# Most API calls (every read) add no custom metric, so `log_metrics` warns on each
# invocation that there was nothing to publish. Expected here, never actionable, and it
# drowned real warnings in the logs: silenced by its exact message, the way Powertools
# documents (only this warning — any other stays visible).
EMPTY_METRICS_WARNING = 'No application metrics to publish'


def silence_empty_metrics_warning() -> None:
    warnings.filterwarnings('ignore', message=EMPTY_METRICS_WARNING, category=UserWarning)


silence_empty_metrics_warning()

# Shared logger instance - service name set via POWERTOOLS_SERVICE_NAME env var
logger = Logger()

# Shared tracer instance - service name set via POWERTOOLS_SERVICE_NAME env var.
# The deferred provider keeps the X-Ray SDK (~350 ms of import, two botocore
# clients) out of every cold start until an invocation is actually sampled —
# see shared/tracing.py.
tracer = Tracer(provider=deferred_xray_provider)

# Shared metrics instance - namespace set via POWERTOOLS_METRICS_NAMESPACE env var
# Default namespace for backwards compatibility
metrics = Metrics(namespace="VoC")

# Every metric names its deployment beside its service (8.00.00): the service names are the same in every deployment,
# so two deployments in one account and region (a `deploymentPrefix` beside another) shared their series and fired
# each other's alarms (shared/ops_alerts.py reads the Deployment dimension too). Powertools keeps the default
# dimensions on the class, so every Metrics instance of the function carries it, after each flush too.
metrics.set_default_dimensions(**deployment_dimensions())


def count_outcome(name: str, outcome: str, failure: str, count: int = 1) -> None:
    """``count`` of the metric ``name`` with its ``Outcome`` dimension, flushed on its own; never raises (a metric
    that cannot be written is logged as ``failure``, and the work it counts goes on)."""
    try:
        with single_metric(name=name, unit=MetricUnit.Count, value=count,
                           namespace=metrics.namespace or 'VoC') as metric:
            metric.add_dimension(name='Outcome', value=outcome)
    except Exception as error:  # noqa: BLE001 - a metric never fails the work it counts
        logger.warning(failure, extra={'error': type(error).__name__})
