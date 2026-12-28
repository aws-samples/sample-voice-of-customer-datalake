"""Read Powertools EMF output back in Lambda handler tests (lambda/ and plugins/ alike)."""
from __future__ import annotations

import json
from collections.abc import Callable

import pytest
from aws_lambda_powertools import Metrics
from aws_lambda_powertools.metrics.provider.cold_start import reset_cold_start_flag


def emf_metric_names(stdout: str) -> set[str]:
    """Every metric name declared by the EMF documents printed to *stdout*.

    Lines that are not JSON objects (ordinary log output) are skipped.
    """
    names: set[str] = set()
    for line in stdout.splitlines():
        if not line.startswith('{'):
            continue
        try:
            doc = json.loads(line)
        except json.JSONDecodeError:
            continue
        for family in doc.get('_aws', {}).get('CloudWatchMetrics', []):
            names.update(m['Name'] for m in family.get('Metrics', []))
    return names


def emf_surface_counts(stdout: str) -> list[tuple[str, str]]:
    """The model check's EMF lines in *stdout*, in order: ``(metric, surface)``.

    A model check count (shared/model_config.py, and the product-doc extractor's own) is one EMF line with a
    ``Surface`` dimension and one metric.
    """
    found: list[tuple[str, str]] = []
    for line in stdout.splitlines():
        if '"CloudWatchMetrics"' in line and '"Surface"' in line:
            document = json.loads(line)
            metric = document['_aws']['CloudWatchMetrics'][0]['Metrics'][0]['Name']
            found.append((metric, document['Surface']))
    return found


def cold_start_metric_names(metrics: Metrics, invoke: Callable[[], object], capsys: pytest.CaptureFixture[str]) -> set[str]:
    """The metric names *invoke* flushes as EMF when it is the FIRST call after a cold start.

    *metrics* is the handler's `Metrics` instance: it is emptied before the call, so
    nothing an earlier test added is counted, and emptied again after it (even when
    the call raises), so nothing this call added leaks into the tests that follow.
    """
    metrics.clear_metrics()
    reset_cold_start_flag()
    try:
        invoke()
    finally:
        out = capsys.readouterr().out
        metrics.clear_metrics()
    return emf_metric_names(out)
