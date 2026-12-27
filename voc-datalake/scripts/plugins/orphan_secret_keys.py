"""List, and with ``--apply`` remove, the keys of the deployment's shared plugin-credentials secret that no plugin
reads (8.00.00; docs/plugin-architecture.md, "Two guards stop one plugin from reading another's keys").

The shared secret (VocIngestionStack ``VocApiSecrets``) holds every plugin's deployment-wide keys as
``<plugin id>_<key>`` (``plugins/_shared/plugin_secrets.py`` ``plugin_secret_prefix``): a plugin reads only the keys
under its own prefix. Before the loader refused an id that is a prefix of another's, and before the integrations API
took only the manifests' ids as ``<source>``, a request could store a key under an invented source (``app_reviews``,
``other``); neither guard removes such a key. This script, once, for one deployment:

1. reads the secret and the ids of every plugin the deployed release loads (the stack's ``LoadedPlugins`` output:
   the enabled ones and the disabled ones, whose saved keys are kept for a re-enable);
2. lists each key under no loaded plugin's prefix (never its value): a key no plugin reads today, and one a later
   plugin whose id it starts with would read. Secrets Manager's own generated ``placeholder`` key is left alone;
3. with ``--apply``, writes the secret back without them, through the API's own writer (``shared/aws.py``
   ``put_secret_json``), but only if the secret did not change since it was read (its ``AWSCURRENT`` version, read
   again just before the write); a secret that moved is refused, and the script says to run it again.

DRY RUN BY DEFAULT. Idempotent: a second run finds nothing. It touches no workspace's credentials (each workspace's
are its own SSM parameters, decision 19). The write is a new secret version: the previous one stays as
``AWSPREVIOUS`` (``aws secretsmanager get-secret-value --version-stage AWSPREVIOUS``) until the next write.

Usage (from voc-datalake/):
    .venv/bin/python scripts/plugins/orphan_secret_keys.py [--stack VocIngestionStack] [--region us-west-2]
    .venv/bin/python scripts/plugins/orphan_secret_keys.py --secret-arn ARN --plugins a,b --apply
"""
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

# `scripts/`, for `operator_common` (which puts `lambda/` on the path), and `plugins/`, for the namespace rule the
# plugins read with.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'plugins'))

from _shared.plugin_secrets import plugin_secret_prefix
from operator_common import stack_output
from shared.aws import put_secret_json

#: The key Secrets Manager generates into the secret (``generateStringKey`` in lib/stacks/ingestion-stack.ts).
GENERATED_KEY: Final = 'placeholder'
#: The ingestion stack's outputs naming the secret and the release's plugin ids (lib/stacks/ingestion-stack.ts).
SECRET_OUTPUT: Final = 'ApiSecretsArn'
PLUGINS_OUTPUT: Final = 'LoadedPlugins'


class SecretChanged(RuntimeError):
    """The secret got a new version between the read and the write: nothing was written."""


@dataclass
class Report:
    keys: int = 0
    kept: int = 0
    orphans: list[str] = field(default_factory=list)
    removed: bool = False


def orphan_keys(secret: dict[str, Any], plugins: Iterable[str]) -> list[str]:
    """The keys under no plugin's prefix, sorted (never Secrets Manager's generated key)."""
    prefixes = tuple(plugin_secret_prefix(plugin) for plugin in plugins)
    return sorted(key for key in secret if key != GENERATED_KEY and not key.startswith(prefixes))


def read_secret(client: Any, secret_id: str) -> tuple[dict[str, Any], str]:
    """The secret's JSON object and its ``AWSCURRENT`` version id; exits when it is not an object."""
    answer = client.get_secret_value(SecretId=secret_id)
    payload = json.loads(answer.get('SecretString') or '{}')
    if not isinstance(payload, dict):
        raise SystemExit(f'{secret_id} does not hold a JSON object: nothing to list')
    return payload, str(answer['VersionId'])


def run(client: Any, secret_id: str, plugins: list[str], *, apply: bool,
        out: Callable[[str], None] = print) -> Report:
    """List the orphan keys, and with ``apply`` write the secret back without them (see the module docstring)."""
    if not plugins:
        raise SystemExit('No plugin ids: pass --plugins or deploy a stack with the LoadedPlugins output')
    secret, version = read_secret(client, secret_id)
    report = Report(keys=len(secret), orphans=orphan_keys(secret, plugins))
    report.kept = report.keys - len(report.orphans)
    for key in report.orphans:
        out(f'orphan key: {key}')
    if not apply or not report.orphans:
        return report
    _, current = read_secret(client, secret_id)
    if current != version:
        raise SecretChanged(f'{secret_id} changed while this ran: nothing written, run it again')
    put_secret_json(client, secret_id, {key: value for key, value in secret.items() if key not in report.orphans})
    report.removed = True
    return report


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    """The command line: a dry run unless ``--apply``."""
    parser = argparse.ArgumentParser(description="List the shared plugin secret's keys that no plugin reads.")
    parser.add_argument('--apply', action='store_true', help='remove them from the secret (default: dry run)')
    parser.add_argument('--secret-arn', help=f'the secret (default: the stack output {SECRET_OUTPUT})')
    parser.add_argument('--plugins', help=f'comma-separated plugin ids (default: the stack output {PLUGINS_OUTPUT})')
    parser.add_argument('--stack', default='VocIngestionStack', help='ingestion stack holding those outputs')
    parser.add_argument('--region', help='AWS region (default: the configured one)')
    return parser.parse_args(argv)


def summary(report: Report, apply: bool) -> str:
    """One line for the end of the run."""
    if apply:
        verb = 'removed' if report.removed else 'nothing to remove'
    else:
        verb = 'would remove (dry run; --apply writes)'
    return f'{report.keys} keys: {report.kept} kept, {len(report.orphans)} orphan ({verb})'


def main(argv: list[str] | None = None) -> int:
    """Resolve the secret and the plugin ids, run once, print the summary."""
    options = parse_args(argv)
    import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

    aws = boto3.session.Session(region_name=options.region)
    cloudformation = aws.client('cloudformation')
    secret_id = options.secret_arn or stack_output(cloudformation, options.stack, SECRET_OUTPUT, 'pass --secret-arn')
    listed = options.plugins or stack_output(cloudformation, options.stack, PLUGINS_OUTPUT, 'pass --plugins')
    plugins = [plugin.strip() for plugin in listed.split(',') if plugin.strip()]
    try:
        report = run(aws.client('secretsmanager'), secret_id, plugins, apply=options.apply)
    except SecretChanged as error:
        print(error, file=sys.stderr)
        return 1
    print(summary(report, options.apply))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
