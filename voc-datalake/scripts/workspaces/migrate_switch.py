"""The projects' switch on every function, as M3's resume checks it before writes open (the route split, slice B,
7.567.00; docs/multi-workspace.md, "The route split" (e4)).

After M3-5's close lifts the freeze, the deployment has moved into default (a mark row and no freeze:
shared/migration_mark.py ``deployment_moved``) and a projects write that names no workspace lands nowhere the
deployment still reads. The projects seam serves default's own keys only with the projects' switch on
(shared/project_request_scope.py ``RESOLVE``: ``PROJECTS_RESOLVE`` exactly ``true`` in the function's environment,
which ``-c workspacesNative=true`` sets on every Lambda at deploy time, lib/utils/workspaces-native.ts
``applyWorkspacesNativeEnv``). So writes may open only once every function the stacks hold carries it, and has
finished taking the configuration that carries it: a function whose update is still in progress (or failed) may
still answer from its old environment, the switch off.

``function_switches(lambda_client, resources)`` reads each Lambda function of the stacks' ``resources``
(CloudFormation's ``StackResourceSummaries``, as scripts/workspaces/migrate_default.py ``stack_resources`` reads them)
by its configuration, one ``GetFunctionConfiguration`` each, as M1's ``deployed_versions`` does: no new IAM for the
operator. It skips CDK's own handlers by their logical id (``CDK_HANDLERS``, LOCKSTEP with
lib/app-workspaces-native.test.ts ``CDK_HANDLERS``: raw ``CfnResource``s the switch's aspect does not visit, which run
none of this repo's code); every other function is reported (``Report``): whether its environment turns the switch on
(``project_request_scope.resolve_switch``, the one rule the functions themselves read at start) and whether its last
update finished (``LastUpdateStatus`` exactly ``Successful``; absent, ``InProgress`` or ``Failed`` is not). Only those
two facts are kept: the rest of each environment is read by the call and dropped here.

The ``live`` alias (lib/utils/snapstart.ts ``SNAPSTART_ALIAS_NAME``, LOCKSTEP): with ``-c snapStart=true`` API
Gateway invokes a SnapStart function's ``live`` alias, a published version whose environment is its own, not
``$LATEST``'s. Each such alias the stacks hold (an ``AWS::Lambda::Alias`` resource, its physical id the alias's ARN,
``arn:...:function:<name>:live``) is read too, as ``GetFunctionConfiguration`` with ``Qualifier='live'`` (the same
action, qualified), and reported on its own as ``<name>:live``: an alias on a version published before the switch
reads as off. Without SnapStart the stacks hold no alias and nothing more is read. An alias weighted between two
versions (``RoutingConfig``'s ``AdditionalVersionWeights``) is read for its primary version only: the qualified read
does not return the weights, and ``GetAlias``, which does, is an action the operator's documented permissions do not
name; the stacks' ``live`` alias sets none (lib/utils/snapstart.ts), so refusing a weighted one is owed, not built
(the CHANGELOG's 7.567.00).

A read that fails (a ``ClientError`` or ``BotoCoreError``: no such function or alias, throttled, denied) is reported
as off with the reason ``unreadable``, never raised: a configuration not read is never a switch on, and the caller
gets every function's answer. An alias whose physical id is not such an ARN is reported unreadable the same way, by
that id.

``switch_off(reports)`` names what still keeps writes shut: each function or alias that is off, not ``Successful``
or unreadable, as ``<name>: <reason>``, sorted by name; and ``NO_FUNCTIONS`` alone when the stacks hold no function
of this repo's (a wrong prefix or a stack not read reads as off, never as "every function on"). An empty answer
means every function carries the switch.

Pure on its clients: no AWS call at import, every loop bounded by ``resources``. M3's resume wires it
(scripts/workspaces/migrate_cutover.py, slice B's second half); this module refuses nothing itself.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.project_request_scope import resolve_switch

#: CDK's own handlers, by their logical id: the S3 auto-delete and bucket notifications handlers and a cross-region
#: export's reader and writer (LOCKSTEP with lib/app-workspaces-native.test.ts ``CDK_HANDLERS``, which proves every
#: other function gets the switch; lambda/shared/test/test_migrate_switch.py reads that regex from its source).
CDK_HANDLERS: Final = re.compile(
    r'^(CustomS3AutoDeleteObjectsCustomResourceProviderHandler|BucketNotificationsHandler|CustomCrossRegionExport)')
#: The resource type of a function in the stacks' resources.
FUNCTION_TYPE: Final = 'AWS::Lambda::Function'
#: The resource type of an alias in the stacks' resources.
ALIAS_TYPE: Final = 'AWS::Lambda::Alias'
#: The alias API Gateway invokes with SnapStart on (LOCKSTEP with lib/utils/snapstart.ts ``SNAPSTART_ALIAS_NAME``).
LIVE_ALIAS: Final = 'live'
#: The one ``LastUpdateStatus`` of a function whose configuration is in force.
UPDATE_SUCCESSFUL: Final = 'Successful'
#: What ``switch_off`` names when the stacks hold no function of this repo's: never read as every function on.
NO_FUNCTIONS: Final = '(no function of the stacks was found)'
#: The reasons a report keeps writes shut.
UNREADABLE: Final = 'unreadable'
SWITCH_OFF: Final = 'the switch is off'
NOT_UPDATED: Final = 'its last update is not Successful'

#: An alias's ARN: ``arn:<partition>:lambda:<region>:<account>:function:<name>:<alias>``.
_ALIAS_ARN: Final = re.compile(r'^arn:[^:]+:lambda:[^:]*:[^:]*:function:([^:]+):([^:]+)$')


@dataclass(frozen=True)
class Report:
    """One function's switch as read (or its ``live`` alias's, named ``<name>:live``): its name, its logical id,
    whether its environment turns the projects' switch on (``on``), its ``LastUpdateStatus`` as read (``status``;
    None when absent), and whether the read failed (``unreadable``: then ``on`` is False and ``status`` None)."""

    name: str
    logical: str
    on: bool
    status: str | None
    unreadable: bool = False

    @property
    def successful(self) -> bool:
        """Whether its last update finished (``LastUpdateStatus`` exactly ``Successful``)."""
        return self.status == UPDATE_SUCCESSFUL

    @property
    def reason(self) -> str | None:
        """Why it keeps writes shut (``UNREADABLE``, ``SWITCH_OFF`` or ``NOT_UPDATED``), or None when it does not."""
        if self.unreadable:
            return UNREADABLE
        if not self.on:
            return SWITCH_OFF
        return None if self.successful else NOT_UPDATED


def is_cdk_handler(logical: str) -> bool:
    """Whether a function's logical id is one of CDK's own handlers (``CDK_HANDLERS``)."""
    return CDK_HANDLERS.match(logical) is not None


def _read(lambda_client: Any, name: str, logical: str, qualifier: str | None = None) -> Report:
    """One configuration read (of ``qualifier``, an alias, when given): its switch and status, or ``unreadable`` when
    the read fails (never raised)."""
    label = name if qualifier is None else f'{name}:{qualifier}'
    asked = {} if qualifier is None else {'Qualifier': qualifier}
    try:
        config = lambda_client.get_function_configuration(FunctionName=name, **asked)
    except (ClientError, BotoCoreError):
        return Report(name=label, logical=logical, on=False, status=None, unreadable=True)
    variables = (config.get('Environment') or {}).get('Variables') or {}
    status = config.get('LastUpdateStatus')
    return Report(name=label, logical=logical, on=resolve_switch(variables),
                  status=None if status is None else str(status))


def _report(lambda_client: Any, resource: Mapping[str, Any]) -> Report | None:
    """A function's or a ``live`` alias's report; None for any other resource, a CDK handler or another alias."""
    kind, logical = resource.get('ResourceType'), str(resource.get('LogicalResourceId', ''))
    physical = str(resource.get('PhysicalResourceId', ''))
    if kind == FUNCTION_TYPE:
        return None if is_cdk_handler(logical) else _read(lambda_client, physical, logical)
    if kind != ALIAS_TYPE:
        return None
    arn = _ALIAS_ARN.match(physical)
    if arn is None:
        return Report(name=physical, logical=logical, on=False, status=None, unreadable=True)
    name, alias = arn.groups()
    return _read(lambda_client, name, logical, alias) if alias == LIVE_ALIAS else None


def function_switches(lambda_client: Any, resources: Iterable[Mapping[str, Any]]) -> list[Report]:
    """Each function of ``resources`` but CDK's handlers, and each ``live`` alias, read by its configuration, in the
    resources' order."""
    return [report for report in (_report(lambda_client, resource) for resource in resources) if report is not None]


#: What ``switch_on`` names for a function whose switch is on (M4's rollback lifts the freeze only with none).
SWITCH_ON: Final = 'the switch is on'


def switch_on(reports: Sequence[Report]) -> list[str]:
    """``<name>: <reason>`` for each report that keeps M4's rollback from lifting the freeze (the switch on, its
    last update not finished, or unreadable), sorted by name; ``[NO_FUNCTIONS]`` for no report at all; empty when
    every function runs without the switch, its update finished: the deployment serves its own keys again."""
    if not reports:
        return [NO_FUNCTIONS]
    named = []
    for report in sorted(reports, key=lambda one: one.name):
        reason = UNREADABLE if report.unreadable else SWITCH_ON if report.on else \
            None if report.successful else NOT_UPDATED
        if reason is not None:
            named.append(f'{report.name}: {reason}')
    return named


def switch_off(reports: Sequence[Report]) -> list[str]:
    """``<name>: <reason>`` for each report that keeps writes shut, sorted by name; ``[NO_FUNCTIONS]`` for no report
    at all; empty when every function carries the switch."""
    if not reports:
        return [NO_FUNCTIONS]
    return [f'{report.name}: {report.reason}' for report in sorted(reports, key=lambda one: one.name)
            if report.reason is not None]
