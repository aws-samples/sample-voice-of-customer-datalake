"""What the engineering agents' two-workspace cases share (engineering_cross_workspace.py, its GitHub routes'
engineering_github_cases.py and their world, engineering_github_world.py): a place's engineering scope, its admin as
the connectors' actor, and one route's case in the suite's shape (cross_workspace_worlds.py ``RouteCase``), each id
read from each place and, without the header, from the deployment's own scope (its ``admins`` group's)."""
from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from typing import Any, Final

from cross_workspace_switch_on_worlds import PLACES, Place
from cross_workspace_worlds import UNKNOWN, RouteCase

__all__ = ['AS_THE_DEPLOYMENT', 'CASE_SIDES', 'HANDLER', 'Getter', 'actor_of', 'case', 'inside', 'scope_id']

CASE_SIDES: Final = ('A', 'B', UNKNOWN)
Getter = Callable[[Place], Any]
#: The agents API's own file (the routes it declares; the routers it includes are named by theirs).
HANDLER: Final = 'agents_handler.py'
#: Why a request naming no workspace keeps the deployment's rows: the middleware leaves the deployment's own scope
#: (shared/engineering_workspace.py), and the routes are the deployment's ``admins`` group's there.
AS_THE_DEPLOYMENT: Final = ("the deployment's own engineering scope (default), its admins group's, as a request "
                            'naming no workspace keeps it (shared/engineering_workspace.py)')


@contextmanager
def inside(place: Place) -> Generator[None]:
    """Inside the place's engineering scope: a workspace's own, the deployment's ``default`` for the deployment."""
    from shared.engineering_scope import scope_of, use_scope

    with use_scope(scope_of(place.ws)):
        yield


def actor_of(place: Place, subject: str | None = None) -> Any:
    """The place's admin as the connectors' actor (``subject``: another person's, named for the place)."""
    from engineering.connectors.connections import Actor

    return Actor(subject=subject or place.owner, name=f'{place.word} admin')


def scope_id(place: Place) -> str:
    """The place's engineering scope id: its workspace's, the deployment's own (``ENGINEERING_SCOPE``) for it."""
    from shared.engineering_scope import ENGINEERING_SCOPE

    return place.ws or ENGINEERING_SCOPE


def case(ids: dict[str, Getter] | None = None, **fields: Any) -> RouteCase:
    """An engineering route's case: each id read from each place (and from the deployment, which check 3 sends
    without the header and check 2 inside A), and without the header the deployment's own scope, its admins'."""
    sides = {side: {name: get(PLACES[side]) for name, get in ids.items()} for side in CASE_SIDES} if ids else {}
    deployment = {name: get(PLACES['deployment']) for name, get in ids.items()} if ids else None
    fields.setdefault('without_a_workspace', AS_THE_DEPLOYMENT)
    fields.setdefault('deployment_admins_without_a_workspace', True)
    return RouteCase(ids=sides, deployment_ids=deployment, **fields)
