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
3. with ``--apply``, writes the secret back without them through the API's own save path, so the run and an API save
   (integrations, scrapers) are held apart and neither is lost: it takes the secret's lease (``shared/leases.py``
   ``LEASE#shared_secret`` in voc-aggregates, the core stack's ``AggregatesTableName``), reads the secret again under
   it and lists the orphan keys again from that read (an API save that landed since the listing is in it), then
   writes with ``shared/shared_secret_writes.py`` ``write`` (a save outside the lease, the engineering issues config,
   landing before the write is kept, key by key) and gives the lease back. A lease another save holds stops the run
   with nothing written, as the API answers 409; so does a secret that kept changing. Run it again.

DRY RUN BY DEFAULT: the dry run takes no lease, writes nothing and reads no table. Idempotent: a second run finds
nothing. It touches no workspace's credentials (each workspace's are its own SSM parameters, decision 19). The
write is a new secret version: the previous one stays as ``AWSPREVIOUS``
(``aws secretsmanager get-secret-value --version-stage AWSPREVIOUS``) until the next write.

Usage (from voc-datalake/; the permissions each needs: docs/plugin-architecture.md):
    .venv/bin/python scripts/plugins/orphan_secret_keys.py [--stack VocIngestionStack] [--region us-west-2]
    .venv/bin/python scripts/plugins/orphan_secret_keys.py --secret-arn ARN --plugins a,b --apply \
        [--core-stack VocCoreStack | --aggregates-table NAME]
"""
from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

# `scripts/`, for `operator_common` (which puts `lambda/` on the path), and `plugins/`, for the namespace rule the
# plugins read with.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'plugins'))

from _shared.plugin_secrets import plugin_secret_prefix
from operator_common import stack_output
from shared import leases, shared_secret_writes
from shared.aws import put_secret_json, secret_object, secret_version
from shared.exceptions import ConflictError

#: The key Secrets Manager generates into the secret (``generateStringKey`` in lib/stacks/ingestion-stack.ts).
GENERATED_KEY: Final = 'placeholder'
#: The ingestion stack's outputs naming the secret and the release's plugin ids (lib/stacks/ingestion-stack.ts).
SECRETS_ARN_OUTPUT: Final = 'ApiSecretsArn'
PLUGINS_OUTPUT: Final = 'LoadedPlugins'
#: The core stack's output naming voc-aggregates, where the secret's lease lives (lib/stacks/core-stack.ts).
TABLE_OUTPUT: Final = 'AggregatesTableName'
LEASE_BUSY: Final = ("another save holds the shared secret's lease (an integrations or scrapers API save, or another "
                     f'run of this script; a holder that died frees it within {leases.LEASE_SECONDS} s): nothing '
                     'written, run it again in a moment')


class NotWritten(RuntimeError):
    """Nothing of this run was written: run it again."""


class LeaseBusy(NotWritten):
    """Another save held the secret's lease (shared/leases.py): the API answers that 409, this run stops."""


class SecretChanged(NotWritten):
    """A save outside the lease kept changing the secret, or changed a key this run removes, during the write
    (``shared_secret_writes.write`` refused it): that save is kept, nothing of this run."""


@dataclass
class Report:
    keys: int = 0
    kept: int = 0
    orphans: list[str] = field(default_factory=list)
    removed: bool = False


def orphan_keys(secret: Mapping[str, Any], plugins: Iterable[str]) -> list[str]:
    """The keys under no plugin's prefix, sorted (never Secrets Manager's generated key)."""
    prefixes = tuple(plugin_secret_prefix(plugin) for plugin in plugins)
    return sorted(key for key in secret if key != GENERATED_KEY and not key.startswith(prefixes))


def read_secret(client: Any, secret_id: str) -> shared_secret_writes.SecretRead:
    """The secret's JSON object and its ``AWSCURRENT`` version id, read as the API's store reads it
    (``shared/aws.py`` ``secret_object``, ``secret_version``); exits when it is not an object."""
    answer = client.get_secret_value(SecretId=secret_id)
    try:
        payload = secret_object(answer)
    except ValueError:
        raise SystemExit(f'{secret_id} does not hold a JSON object: nothing to list') from None
    return shared_secret_writes.SecretRead(secret_version(answer), payload)


def _report(secret: Mapping[str, Any], plugins: list[str]) -> Report:
    """What one read of the secret holds: its keys, the kept ones and the orphans."""
    orphans = orphan_keys(secret, plugins)
    return Report(keys=len(secret), kept=len(secret) - len(orphans), orphans=orphans)


def _take_lease(table: Any, secret_id: str) -> str:
    """The secret's lease, as an API save takes it (shared/workspace_plugin_store.py ``SharedSecretStore.write``);
    ``LeaseBusy`` while another save holds it (the API's 409; it does not retry, nor does this)."""
    try:
        return leases.take(table, shared_secret_writes.LEASE_NAME, busy=LEASE_BUSY)
    except ConflictError as error:
        raise LeaseBusy(f'{secret_id}: {error.message}') from error


def _remove(client: Any, secret_id: str, plugins: list[str], listed: Report, out: Callable[[str], None]) -> Report:
    """Under the lease: read the secret again, list its orphans again from that read, and write it back without them
    through the API's writer. No API save lands while the lease is held, and one that landed since the listing is in
    this read, so the document written is never the one listed before the lease."""
    fresh = read_secret(client, secret_id)
    report = _report(fresh.values, plugins)
    if report.orphans != listed.orphans:
        out('the secret changed since it was listed; under the lease its orphan keys are:')
        for key in report.orphans:
            out(f'orphan key: {key}')
    if not report.orphans:
        return report
    kept = {key: value for key, value in fresh.values.items() if key not in report.orphans}
    try:
        # (its version check: a save outside the lease since this read is kept, key by key, or this run refused)
        shared_secret_writes.write(client, secret_id, put_secret_json, fresh, kept)
    except ConflictError as error:
        raise SecretChanged(f'{secret_id} changed during the write ({error.message}): nothing of this run written, '
                            'run it again') from error
    report.removed = True
    return report


def run(client: Any, secret_id: str, plugins: list[str], *, apply: bool, lease_table: Any = None,
        out: Callable[[str], None] = print) -> Report:
    """List the orphan keys, and with ``apply`` write the secret back without them under its lease (see the module
    docstring); ``lease_table`` is voc-aggregates, needed with ``apply`` only."""
    if not plugins:
        raise SystemExit('No plugin ids: pass --plugins or deploy a stack with the LoadedPlugins output')
    report = _report(read_secret(client, secret_id).values, plugins)
    for key in report.orphans:
        out(f'orphan key: {key}')
    if not apply or not report.orphans:
        return report
    if lease_table is None:
        raise SystemExit("--apply needs voc-aggregates, where the API's saves take the secret's lease: nothing written")
    holder = _take_lease(lease_table, secret_id)
    try:
        return _remove(client, secret_id, plugins, report, out)
    finally:
        leases.release(lease_table, shared_secret_writes.LEASE_NAME, holder)


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    """The command line: a dry run unless ``--apply``."""
    parser = argparse.ArgumentParser(description="List the shared plugin secret's keys that no plugin reads.")
    parser.add_argument('--apply', action='store_true', help='remove them from the secret (default: dry run)')
    parser.add_argument('--secret-arn', help=f'the secret (default: the stack output {SECRETS_ARN_OUTPUT})')
    parser.add_argument('--plugins', help=f'comma-separated plugin ids (default: the stack output {PLUGINS_OUTPUT})')
    parser.add_argument('--stack', default='VocIngestionStack', help='ingestion stack holding those outputs')
    parser.add_argument('--core-stack', default='VocCoreStack',
                        help=f'with --apply: the core stack, whose {TABLE_OUTPUT} names the lease table')
    parser.add_argument('--aggregates-table', help='with --apply: the voc-aggregates table (default: that output)')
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
    secret_id = options.secret_arn or stack_output(cloudformation, options.stack, SECRETS_ARN_OUTPUT, 'pass --secret-arn')
    listed = options.plugins or stack_output(cloudformation, options.stack, PLUGINS_OUTPUT, 'pass --plugins')
    plugins = [plugin.strip() for plugin in listed.split(',') if plugin.strip()]
    lease_table = None
    if options.apply:
        # (the dry run reads no table: it takes no lease)
        table_name = options.aggregates_table or stack_output(
            cloudformation, options.core_stack, TABLE_OUTPUT, 'pass --aggregates-table')
        lease_table = aws.resource('dynamodb').Table(table_name)
    try:
        report = run(aws.client('secretsmanager'), secret_id, plugins, apply=options.apply, lease_table=lease_table)
    except NotWritten as error:
        print(error, file=sys.stderr)
        return 1
    print(summary(report, options.apply))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
