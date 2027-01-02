"""The administrators' opt-in hard cap on engineering runs (``hard_cap``, off by default), and (7.58.00) each role's
model choice (``ROLE_MODELS_KEY``, below).

One row in voc-agents, ``SETTINGS#engineering`` / ``HARD_CAP`` (the deployment's; a workspace's own,
``WS#{ws}#SETTINGS#engineering``, behind the projects seam since 3g3-c), beside the workflows whose budgets it caps:
the Agents API writes it (an administrator's PUT /agents/engineering/settings) and the runtime reads it (start_run's
GetItem of this one key, since 8.00.00 in the run's scope's partition: ``scope_settings``). Each change also writes a
create-only history row, ``LOG#<at>#<n>`` (D1, D4: who, when, what), in the same transaction, so the setting and its
history never drift; since 8.00.00 (stream A3) in the setting's audit partition (shared/engineering_settings_rows.py
``history_put``, who by their sub alone: stream R3A), before it in the same partition.

With the hard cap on, a run's first start with its flow's monthly budget gets a cost cap of what is left of the flow's
month (``runtime/runs.py hard_capped``: the budget less the flow's month total and what its live hard-capped runs
hold), the smaller of that and any cap it was given, and is refused before anything is written when nothing is left.
Since 8.00.00 the cap is held on the flow's month until the run is settled (``engineering/budget_holds.py``), so runs
of one flow started at once never pass its budget together. It counts session time and each model's tokens at its
price (spend.py). Off (the default), nothing changes.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final

from shared.dynamo_values import text_or_none as _text
from shared.engineering_runs_scope import engineering_runs_workspace
from shared.engineering_settings_rows import history_put, read_setting, setting_key, transact_setting
from shared.ws_repo import WorkspaceScope

#: The hard cap's one row (voc-agents).
SETTINGS_KEY: Final = {'pk': 'SETTINGS#engineering', 'sk': 'HARD_CAP'}
#: Who an unnamed change is recorded as (never a blank in the history).
UNNAMED: Final = 'unknown'
_MAX_NAME: Final = 128


def scope_settings() -> WorkspaceScope | None:
    """(8.00.00) Whose engineering settings the running invocation reads: the workspace its engineering scope names
    (shared/engineering_scope.py ``current_scope``: a run's, set from its event; a request's, set by the Agents API's
    middleware), its own ``WS#{ws}#SETTINGS#engineering``; None for the literal ``default`` scope, the deployment's
    ``SETTINGS#engineering``. A workspace with no row of its own reads the code's defaults, never the deployment's. The
    scope as the engineering agents' other voc-agents rows take it (shared/engineering_runs_scope.py)."""
    return engineering_runs_workspace()


@dataclass(frozen=True)
class HardCap:
    on: bool = False
    updated_at: str | None = None
    updated_by: str | None = None

    def view(self) -> dict[str, Any]:
        return {'hard_cap': self.on, 'updated_at': self.updated_at, 'updated_by': self.updated_by}


def read_hard_cap(table: Any, *, workspace: WorkspaceScope | None = None) -> HardCap:
    """The hard cap as last saved (consistent: a change applies to the next start at once); off when never saved.
    ``workspace``: the workspace's own row (3g3-c, ``WS#{ws}#SETTINGS#engineering``), None the deployment's."""
    item = read_setting(table, 'engineering', SETTINGS_KEY['sk'], workspace)
    return HardCap(on=item.get('hard_cap') is True, updated_at=_text(item.get('updated_at')),
                   updated_by=_text(item.get('updated_by')))


def save_hard_cap(table: Any, *, on: bool, by: str, by_sub: str, at: datetime,
                  workspace: WorkspaceScope | None) -> HardCap:
    """Save the hard cap's state, with its history row, in one transaction; the hard cap as saved. ``by``: the name the
    setting row shows, ``by_sub``: the caller's sub, the history row's who. ``workspace``: the workspace's own row,
    with its registry row in the same transaction (shared/engineering_workspace.py)."""
    when, name = _when_and_who(at, by)
    _save_with_history(table, setting_key('engineering', SETTINGS_KEY['sk'], workspace), {
        'UpdateExpression': 'SET hard_cap = :on, updated_at = :at, updated_by = :by',
        'ExpressionAttributeValues': {':on': on, ':at': when, ':by': name}}, {'hard_cap': on}, when, by_sub,
        workspace=workspace)
    return HardCap(on=on, updated_at=when, updated_by=name)


def _when_and_who(at: datetime, by: str) -> tuple[str, str]:
    """A change's time (UTC, ISO 8601) and who made it, as recorded: printable, at most ``_MAX_NAME``, never blank."""
    return at.astimezone(UTC).isoformat(), ''.join(char for char in by if char.isprintable())[:_MAX_NAME] or UNNAMED


def _save_with_history(table: Any, key: dict[str, str], update: dict[str, Any], change: dict[str, Any], when: str,
                       by_sub: str, *, workspace: WorkspaceScope | None) -> None:
    """One settings row's update and its create-only history row (``LOG#<at>#<n>`` in the setting's audit partition:
    ``change``, who by their sub alone and when; D1, D4) in one transaction, so the setting and its history never
    drift; in a workspace through its view, with the partition's registry row."""
    transact_setting(table, [
        {'Update': {'Key': key, **update}},
        history_put('engineering', workspace, when, {**change, 'at': when}, by_sub=by_sub),
    ], which='engineering', workspace=workspace, at=when)


# -- the roles' models (7.58.00) ------------------------------------------------------------------------------------

#: Each role's model choice (``runtime/harness/model_choice.py``), one row beside the hard cap's: an attribute per role
#: that has one (``model:<role>``, with ``at:<role>`` and ``by:<role>``), so a change of one role is one atomic update
#: that never reads or rewrites another's. The Agents API writes it (an administrator's Registry ``PUT …/registry/<role>
#: /model``, with its history row), the runtime reads it at a run's first start (a GetItem in the hard cap's partition)
#: and records it on the run's META, which its launches apply. The deployment's key; a workspace's is the same sort key
#: in its own ``WS#{ws}#SETTINGS#engineering`` (8.00.00: ``workspace``, below), with no fallback to the deployment's.
ROLE_MODELS_KEY: Final = {'pk': 'SETTINGS#engineering', 'sk': 'ROLE_MODELS'}
_MODEL: Final = 'model:'


@dataclass(frozen=True)
class RoleModel:
    choice: str
    updated_at: str | None = None
    updated_by: str | None = None

    def view(self) -> dict[str, Any]:
        return {'model_choice': self.choice or None, 'updated_at': self.updated_at, 'updated_by': self.updated_by}


def read_role_models(table: Any, *, workspace: WorkspaceScope | None = None) -> dict[str, RoleModel]:
    """Each role's model choice as last saved (consistent), only the roles that have one ({} when never saved).
    ``workspace``: the workspace's own row (8.00.00), None the deployment's."""
    item = read_setting(table, 'engineering', ROLE_MODELS_KEY['sk'], workspace)
    found: dict[str, RoleModel] = {}
    for name, value in item.items():
        role = name.removeprefix(_MODEL)
        if name.startswith(_MODEL) and isinstance(value, str) and value:
            found[role] = RoleModel(value, _text(item.get(f'at:{role}')), _text(item.get(f'by:{role}')))
    return found


def save_role_model(table: Any, *, role: str, choice: str, by: str, by_sub: str, at: datetime,
                    workspace: WorkspaceScope | None) -> RoleModel:
    """Save ``role``'s model choice ('' clears it: the role's default again), checked by the caller, with its history
    row, in one transaction; the choice as saved. ``by``: the name the setting row shows, ``by_sub``: the caller's sub,
    the history row's who. ``workspace``: the workspace's own row, with its registry row in the same transaction
    (8.00.00), None the deployment's."""
    when, name = _when_and_who(at, by)
    names = {'#m': f'{_MODEL}{role}', '#a': f'at:{role}', '#b': f'by:{role}'}
    update = ({'UpdateExpression': 'SET #m = :m, #a = :at, #b = :by',
               'ExpressionAttributeValues': {':m': choice, ':at': when, ':by': name}} if choice else
              {'UpdateExpression': 'SET #a = :at, #b = :by REMOVE #m',
               'ExpressionAttributeValues': {':at': when, ':by': name}})
    _save_with_history(table, setting_key('engineering', ROLE_MODELS_KEY['sk'], workspace),
                       {'ExpressionAttributeNames': names, **update},
                       {'role_model': {'role': role, 'model': choice}}, when, by_sub, workspace=workspace)
    return RoleModel(choice, when, name)
