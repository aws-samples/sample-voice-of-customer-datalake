"""The owner and the members a project has on the target (the import's half that reads people).

A Cognito sub is minted per user pool, so the owner and each member are found in the target pool by email
(users.py). In a workspace (`--workspace`) each must also belong to it, by their `MEMBER#` row (target.py
`Target.role_of`): the owner as an editor or admin, the roles that may make a project there (api/projects.py
`create_project` refuses a viewer), and each kept member in any role. An owner the target cannot use is a refusal
unless `--owner-email` names one it can; a member it cannot keep is dropped and reported.
"""
from __future__ import annotations

from typing import Any

from project_bundle.target import OWNER_ROLES, Target
from project_bundle.users import TargetUser, UserDirectory


def _missing(email: object) -> str:
    return str(email) if email else '(no email)'


def _not_a_member(target: Target, user: TargetUser) -> bool:
    return target.scope is not None and target.role_of(user.sub) is None


def _owner_refusal(target: Target, user: TargetUser | None) -> str | None:
    """Why `user` may not own the project on the target (None: they may)."""
    if user is None:
        return 'is not in the target user pool'
    if target.scope is None:
        return None
    role = target.role_of(user.sub)
    if role is None:
        return f'is not a member of workspace {target.named}'
    if role not in OWNER_ROLES:
        return f'is a {role} of workspace {target.named} (an owner there is an editor or admin)'
    return None


def resolve_owner(summary: dict[str, Any], users: UserDirectory, owner_email: str | None, target: Target,
                  notes: list[str], refusals: list[str]) -> TargetUser | None:
    """The project's owner on the target: the bundle owner's email, else `--owner-email`; None with a refusal."""
    named = _missing(summary.get('owner_email'))
    owner = users.find(summary.get('owner_email'))
    why = _owner_refusal(target, owner)
    if why is None:
        return owner
    if not owner_email:
        refusals.append(f'owner {named} {why}; pass --owner-email')
        return None
    fallback = users.find(owner_email)
    fallback_why = 'matches no single user in the target pool' if fallback is None else _owner_refusal(
        target, fallback)
    if fallback_why is not None:
        refusals.append(f'--owner-email {owner_email} {fallback_why}')
        return None
    notes.append(f'owner {named} {why}; using --owner-email')
    return fallback


def resolve_members(summary: dict[str, Any], users: UserDirectory, target: Target,
                    notes: list[str]) -> dict[str, TargetUser]:
    """Source sub -> target user, for every member the target can keep (the others dropped, each noted)."""
    found = {}
    for member in summary.get('members') or []:
        named = member.get('email') or member.get('sub')
        user = users.find(member.get('email'))
        if user is None:
            notes.append(f'member {named} is not in the target pool; dropped')
        elif _not_a_member(target, user):
            notes.append(f'member {named} is not a member of workspace {target.named}; dropped')
        else:
            found[str(member['sub'])] = user
    return found
