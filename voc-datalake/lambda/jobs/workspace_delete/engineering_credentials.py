"""A deleted workspace's own engineering parameters, found by path (8.00.00, W7d; D8: no workspace's credential is
left behind, and none of another's is reached).

Each workspace's engineering credentials sit under its own segment of the three engineering paths
(shared/engineering_parameters.py): its connections' and GitHub Apps' ``{prefix}ws/<ws>/…``, its write tokens'
``{token_prefix}ws/<ws>/…`` and its Kiro key's ``…/engineering-kiro/ws/<ws>/api-key``. The hard delete's
``engineering_agents`` sweep deletes the names its connection and App rows give (sweeps.py), and then every parameter
still under those segments, whether a row names it or not (a row lost, a write that outlived its row, a Kiro key
stored before the deployment's harness changed): a listing of each segment, ``GetParametersByPath`` with
``Recursive``, names only (``WithDecryption`` off; the role may not decrypt through SSM), ``SEGMENT_PAGE`` a page,
each page deleted before the next listing (no cursor: what was listed is gone, so the next call lists what is left,
and a job resumed after a hand-over lists again).

``GetParametersByPath`` is the call whose IAM can be held to the segment: Parameter Store authorizes it against the
path the request names ("How Parameter Store authorizes parameter retrieval", ps-retrieval-authorization.html), so
the role's grant names each segment's path of one workspace id's shape and nothing above it
(lib/stacks/workspace-delete-engineering.ts ``engineeringListedSegments``). ``DescribeParameters`` with a ``Path``
filter is authorized on ``*`` (no resource-level permission, the same page's table), so it is not used.

The deployment's own engineering scope (``default``, or default's id on a deployment the migration moved) keeps the
names of before, with no segment: none is listed for it (``segment_paths`` answers none), and M4's discard lists
none either (sweeps.py ``own_segments``).
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any, Final

from shared.engineering_parameters import credentials_workspace_id, scoped_name, scoped_prefix
from shared.ws_repo import OutOfScopeError

__all__ = ['SEGMENT_PAGE', 'listed_names', 'segment_paths', 'under_segments']

#: The names one listing answers at most: SSM's own page limit for GetParametersByPath, and what one DeleteParameters
#: takes.
SEGMENT_PAGE: Final = 10


def segment_paths(ws: str, *, connections_prefix: str, tokens_prefix: str, kiro_key: str) -> tuple[str, ...]:
    """The workspace ``ws``'s own segment of each engineering path the job is told (no trailing ``/``): the
    connections' (with its Apps), the write tokens' and, when the job is told the Kiro key's name, the Kiro key's;
    none for the deployment's own engineering scope, whose names carry no segment."""
    if credentials_workspace_id(ws) is None:
        return ()
    paths = [scoped_prefix(connections_prefix, ws), scoped_prefix(tokens_prefix, ws)]
    if kiro_key:
        paths.append(f'{scoped_name(kiro_key, ws).rpartition("/")[0]}/')
    return tuple(path.removesuffix('/') for path in paths if path)


def under_segments(name: str, segments: Iterable[str]) -> bool:
    """Whether ``name`` is a parameter under one of ``segments`` (at any depth)."""
    return any(name.startswith(f'{segment}/') for segment in segments)


def listed_names(ssm: Any, segment: str, limit: int = SEGMENT_PAGE) -> list[str]:
    """The names of the first page (at most ``limit``) of the parameters under ``segment``, never their values: one
    GetParametersByPath, ``Recursive``, ``WithDecryption`` off. Every name answered is checked to be under the segment
    (``OutOfScopeError`` otherwise, before any delete)."""
    response = ssm.get_parameters_by_path(Path=segment, Recursive=True, WithDecryption=False, MaxResults=limit)
    names = [str(parameter.get('Name') or '') for parameter in response.get('Parameters') or []]
    if not all(under_segments(name, (segment,)) for name in names):
        raise OutOfScopeError("a parameter outside the workspace's engineering segment")
    return names
