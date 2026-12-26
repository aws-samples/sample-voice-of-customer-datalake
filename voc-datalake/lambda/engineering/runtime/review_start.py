"""A review run's start (8.00.00, docs/autonomous-engineering.md, "The PR review flow"): the pull request it reviews,
read through the broker before anything is written.

The Agents API's ``POST /agents/engineering/runs`` names one pull request (its number) of the connection's repository
for a flow that takes one (its ``definition.inputs`` hold a ``pull_request_ref``), and no commit: voc-engineering-start
reads the pull request with the broker's ``head`` (its own role's operation, ``broker_head.py``), refuses a number that
is no pull request of the repository or one that is not open, and starts the run on its head commit, with the pull
request on META's ``review`` (``run_links.ReviewLink``: host, number, address, head commit, base branch). The broker
then lets the review roles comment on that pull request alone and reads its changed files for a ``pr_files`` map
(``connectors/records.py``, ``broker.py``). Reads only: the broker writes nothing for it.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from engineering.learning.reactions_broker import BrokerAnswered, BrokerUnavailable
from engineering.runtime.broker_head import Head
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.runs import StartReadFailed

#: How the start reads a head (``broker_head.BrokerHead``, called as the start function's own role).
ReadHead = Callable[..., Head]


def resolved_review(event: Mapping[str, Any], number: int, read_head: ReadHead) -> tuple[str, dict[str, Any]]:
    """The commit a review run starts on (its pull request's head) and META's ``review`` for it (``runs.start``
    checks it again: ``_review_item``). A start that names a commit too is refused; so is a number that is no pull
    request of the repository, one that is closed or merged, and a broker refusal (in its words); a broker that cannot
    be reached is ``StartReadFailed`` (nothing is written: start it again)."""
    if event.get('commit'):
        raise RuntimeRefused('a pull request\'s review runs on its head commit: a start that names the pull request '
                             'names no commit')
    repository, branch = str(event.get('repo', '')), str(event.get('default_branch', ''))
    try:
        head = read_head(str(event.get('connection', '')), repository, branch, pull_request=number)
    except BrokerAnswered as refused:
        if 400 <= refused.status < 500:
            raise RuntimeRefused(f'the repository refused the start: {refused.reason or refused}') from refused
        raise StartReadFailed('the pull request could not be read: start the run again') from refused
    except (BrokerUnavailable, KeyError) as error:
        raise StartReadFailed('the pull request could not be read: start the run again') from error
    found = head.pull_request
    if found is None:
        raise RuntimeRefused(f'#{number} is not a pull request of {repository}')
    if found.state != 'open':
        raise RuntimeRefused(f'pull request #{number} of {repository} is {found.state}: only an open one is reviewed')
    return found.head_commit, {'host': str(event.get('host', '')), 'number': number, 'commit': found.head_commit,
                               'base': found.base}
