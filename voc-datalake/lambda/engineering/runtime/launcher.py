"""The launcher: the only code that gives an agent's session AWS credentials.

It runs outside every session (in voc-engineering-runtime and voc-engineering-delivery). For each agent it assumes that agent role's ONE
fixed execution role (never a role per run), with session tags naming the workspace, the run, the agent and the
connection (``ws``, ``run``, ``agent``, ``connection``: the roles' IAM conditions read them) and the session name
``<run ULID>.<agent index>`` (the broker and the board's API read identity from it: connectors/identity.py). Sessions last 15 minutes; the supervisor renews them each tick (and a
wake, in voc-engineering-delivery) through the launcher, which refuses the agents of a stopped run, so a stop cuts that run's sessions within 15
minutes although the roles are shared, and its sessions are ended at once anyway.

Only a Kiro session may read the Kiro key (7.615.00; voc-lead's 19:41 and 21:53): a session's commands run with its
role's credentials, so a native session of a role that may run on Kiro is assumed with ``NATIVE_SESSION_POLICY``, which
allows what the role allows (a session's permissions are the role's and its policy's both) and denies reading the key's
parameter; a Kiro session is assumed with none, its role's own read (lib/stacks/engineering-kiro.ts) its whole grant.
The policy's JSON copy (``native_session_policy.json``, test-only: bundles ship no JSON) is what the CDK test
evaluates against the roles' statements (lib/stacks/engineering-kiro-session-policy.test.ts); a test holds them equal.

A ``RoleSession`` is never stored: no readable ``repr``, refuses pickling; only the session's runner gets it.
"""
from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final, NoReturn

from engineering.connectors.identity import current_ws
from engineering.runtime.interface import (
    MAX_SESSION_NAME,
    ROLES,
    RuntimeRefused,
    agent_index,
    check_id,
    check_run_id,
)
from engineering.runtime.tokens import TokenNotStorable

SESSION_SECONDS: Final = 15 * 60
MAX_AGENT_INDEX: Final = 999
#: A session with less than this left is renewed at the next tick.
RENEW_MARGIN_SECONDS: Final = 6 * 60
#: The roles' ARN prefix in ``ENGINEERING_AGENT_ROLES`` (``arn:<partition>:iam::<account>:role/``: the roles keep IAM's
#: default path, lib/stacks/engineering-runtime.test.ts) and a role's name (IAM's characters, at most 64).
_ROLE_ARN_PREFIX: Final = re.compile(r'arn:aws[a-z-]*:iam::\d{12}:role/')
_ROLE_NAME: Final = re.compile(r'[\w+=,.@-]{1,64}')
#: Every read of an SSM parameter by name or path (the key is one parameter; a path read could list it).
_PARAMETER_READS: Final = ('ssm:GetParameter', 'ssm:GetParameters', 'ssm:GetParametersByPath',
                           'ssm:GetParameterHistory')
#: The Kiro key's parameter, prefixed or not (``/[<prefix>-]voc/engineering-kiro/api-key``), in any partition, region
#: and account (the roles' ARNs may be any partition's, ``_ROLE_ARN_PREFIX``).
KIRO_KEY_ARN_PATTERN: Final = 'arn:*:ssm:*:*:parameter/*engineering-kiro/*'
#: A native session's policy: whatever its role allows, but the Kiro key's parameter.
NATIVE_SESSION_POLICY: Final[dict[str, Any]] = {
    'Version': '2012-10-17',
    'Statement': [
        {'Sid': 'WhatTheRoleAllows', 'Effect': 'Allow', 'Action': '*', 'Resource': '*'},
        {'Sid': 'NoKiroKeyOnNative', 'Effect': 'Deny', 'Action': list(_PARAMETER_READS),
         'Resource': KIRO_KEY_ARN_PATTERN},
    ],
}
_NATIVE_POLICY_TEXT: Final = json.dumps(NATIVE_SESSION_POLICY, separators=(',', ':'))
#: (8.00.00) A voice session's policy (``Launcher.voice_for``): of what its role allows, only putting events (the role's
#: own grant holds the bus and its own source; the bus's policy holds that source too).
VOICE_SESSION_POLICY: Final[dict[str, Any]] = {
    'Version': '2012-10-17',
    'Statement': [{'Sid': 'OnlyPutEvents', 'Effect': 'Allow', 'Action': 'events:PutEvents', 'Resource': '*'}],
}
_VOICE_POLICY_TEXT: Final = json.dumps(VOICE_SESSION_POLICY, separators=(',', ':'))
#: (8.00.00, G249) A benchmark session's policy (``Launcher.bench_for``): of what its role allows, only the model calls
#: of the skills it measures and the run's objects (the role's own grants hold them to its models, the run's keys for a
#: read and the session's own agent keys for a write), with the bucket's key through S3. No board, broker, bus, queue
#: or parameter: the session reads its request and writes its scorecards, nothing else.
BENCH_SESSION_POLICY: Final[dict[str, Any]] = {
    'Version': '2012-10-17',
    'Statement': [{'Sid': 'OnlyModelsAndRunObjects', 'Effect': 'Allow',
                   'Action': ['bedrock:InvokeModel', 'bedrock:InvokeModelWithResponseStream', 's3:GetObject',
                              's3:PutObject', 'kms:Decrypt', 'kms:GenerateDataKey'],
                   'Resource': '*'}],
}
_BENCH_POLICY_TEXT: Final = json.dumps(BENCH_SESSION_POLICY, separators=(',', ':'))


class RunStopped(RuntimeRefused):
    """The launcher refuses the agents of a stopped run."""


@dataclass(frozen=True, repr=False, eq=False)
class RoleSession:
    access_key_id: str
    secret_access_key: str
    session_token: str
    expires_at: float

    def __repr__(self) -> str:
        return f'RoleSession(<hidden>, expires_at={self.expires_at:.0f})'

    def __reduce__(self) -> NoReturn:
        raise TokenNotStorable('a role session is never stored')

    def process_credentials(self) -> dict[str, Any]:
        """The ``credential_process`` JSON the runner keeps for the agent user (and the cache mount)."""
        return {'Version': 1, 'AccessKeyId': self.access_key_id, 'SecretAccessKey': self.secret_access_key,
                'SessionToken': self.session_token,
                'Expiration': datetime.fromtimestamp(self.expires_at, UTC).isoformat()}


def session_name(run_id: str, index: int) -> str:
    """``<run ULID>.<agent index>``, as the broker and the board read it (connectors/identity.py); refused, never
    cut, past IAM's 64 characters, so no two agents share one identity."""
    if not 0 <= index <= MAX_AGENT_INDEX:
        raise RuntimeRefused(f'an agent index is 0-{MAX_AGENT_INDEX}')
    name = f'{check_run_id(run_id)}.{index}'
    if len(name) > MAX_SESSION_NAME:
        raise RuntimeRefused(f'session name {name!r} is over {MAX_SESSION_NAME} characters')
    return name


def agent_role_arns(raw: str) -> dict[str, str]:
    """Each agent role's execution role ARN, from ``ENGINEERING_AGENT_ROLES`` (lib/stacks/engineering-runtime.ts):
    ``{"arn_prefix": "arn:<partition>:iam::<account>:role/", "names": {<agent role>: <role name>}}``, the names apart
    from their one prefix so the runtime's 4 KB environment keeps its headroom (8.00.00, W7d). Refused (never
    guessed) when the prefix or a name is not one IAM gives."""
    loaded = json.loads(raw)
    prefix, names = (loaded.get('arn_prefix'), loaded.get('names')) if isinstance(loaded, dict) else (None, None)
    if not isinstance(prefix, str) or not _ROLE_ARN_PREFIX.fullmatch(prefix) or not isinstance(names, dict):
        raise RuntimeRefused('ENGINEERING_AGENT_ROLES is not {"arn_prefix": <a role ARN prefix>, "names": {...}}')
    arns: dict[str, str] = {}
    for role, name in names.items():
        if not isinstance(role, str) or not isinstance(name, str) or not _ROLE_NAME.fullmatch(name):
            raise RuntimeRefused(f'ENGINEERING_AGENT_ROLES names no IAM role for {str(role)[:40]!r}')
        arns[role] = f'{prefix}{name}'
    return arns


class Launcher:
    def __init__(self, sts: Any, role_arns: Mapping[str, str]) -> None:
        missing = ROLES - role_arns.keys()
        if missing:
            raise RuntimeRefused(f'no execution role for {sorted(missing)}')
        self._sts = sts
        self._roles = dict(role_arns)

    def session_for(self, *, role: str, connection: str, run_id: str, agent_id: str, stopped: bool,
                    kiro: bool) -> RoleSession:
        """The agent's role session; ``kiro``: whether its harness is Kiro's (a native one is denied the key)."""
        if stopped:
            raise RunStopped(f'run {run_id} is stopped: its agents get no new session')
        return self._assume(role=role, connection=connection, run_id=run_id, agent_id=agent_id,
                            policy={} if kiro else {'Policy': _NATIVE_POLICY_TEXT})

    def voice_for(self, *, role: str, connection: str, run_id: str, agent_id: str) -> RoleSession:
        """(8.00.00) A role session that may only put events (``VOICE_SESSION_POLICY``): the run's coach saying its
        proposal from its own source (runtime/coach_voice.py), outside any agent session. Tagged as every session, so
        the role's own source (``voc.engineering/<role's>/<ws>/<run>``) is the run's."""
        return self._assume(role=role, connection=connection, run_id=run_id, agent_id=agent_id,
                            policy={'Policy': _VOICE_POLICY_TEXT})

    def bench_for(self, *, role: str, connection: str, run_id: str, agent_id: str) -> RoleSession:
        """(8.00.00, G249) A benchmark session's role session (``BENCH_SESSION_POLICY``): a coach's proposed version
        measured in a session of the run it came from (runtime/benchmark_run.py), outside any of the run's agents.
        Tagged as every session, so the role's grants hold it to the run's keys and its own agent keys."""
        return self._assume(role=role, connection=connection, run_id=run_id, agent_id=agent_id,
                            policy={'Policy': _BENCH_POLICY_TEXT})

    def _assume(self, *, role: str, connection: str, run_id: str, agent_id: str,
                policy: Mapping[str, str]) -> RoleSession:
        # The tags the roles' conditions read (the bus source, the S3 prefixes, the queues); the session name the
        # broker and the board read. Both from the same ids, so they never disagree.
        answer = self._sts.assume_role(
            RoleArn=self._roles[role], RoleSessionName=session_name(run_id, agent_index(agent_id, role)),
            DurationSeconds=SESSION_SECONDS,
            Tags=[{'Key': 'ws', 'Value': current_ws()}, {'Key': 'run', 'Value': run_id},
                  {'Key': 'agent', 'Value': agent_id}, {'Key': 'connection', 'Value': check_id('connection', connection)}],
            **policy)
        credentials = answer['Credentials']
        expiration = credentials['Expiration']
        expires = expiration.timestamp() if isinstance(expiration, datetime) else float(expiration)
        return RoleSession(access_key_id=credentials['AccessKeyId'], secret_access_key=credentials['SecretAccessKey'],
                           session_token=credentials['SessionToken'], expires_at=expires)
