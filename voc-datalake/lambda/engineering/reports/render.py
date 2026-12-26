"""A report as Markdown: the run page shows it, and the PR report's goes into the pull request's description.

Every string an agent, a repository or a person wrote goes through ``text.cell`` (one line, Markdown-inert); the PR
report adds the quality gate's own section, rendered from its checked record.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from engineering.quality_gate.record import GateRecord
from engineering.quality_gate.text import cell

TITLES = {'commit': 'Commit report', 'pr': 'Pull request report', 'goal': 'Goal report'}


def _cost_lines(report: Mapping[str, Any]) -> list[str]:
    cost, time = report['cost'], report['time']
    seconds = time['seconds']
    return [
        '### Cost and time', '',
        (f'- Cost: ${cost["usd"]} (as metered); tokens in {cost["input_tokens"]}, '
         f'out {cost["output_tokens"]}; session-seconds {cost["microvm_seconds"]}; events {cost["events"]}'),
        f'- Time: {cell(time["started_at"], 40) or "not started"} to {cell(time["ended_at"], 40) or "running"}'
        + (f' ({seconds} s)' if seconds is not None else ''),
        # (never in a pull request's report: its Markdown is the PR's description, in the target repository)
        *(_budget_lines(cost.get('budget')) if report['level'] != 'pr' else []),
    ]


def _budget_lines(budget: Mapping[str, Any] | None) -> list[str]:
    """The flow's monthly budget and its flag (measured: session time only until tokens are priced)."""
    if not budget:
        return []
    line = f'- Flow budget: ${budget["monthly_usd"]:,.2f} a month'
    if budget.get('alert_percent'):
        line += f'; its month passed {budget["alert_percent"]}% of it ({cell(str(budget["alert_month"]), 10)})'
    return [line + ' (session time only until tokens are priced)']


def _agent_lines(report: Mapping[str, Any]) -> list[str]:
    lines = ['', '### Agents', '', '| Agent | Role | Skill version | Model |', '|---|---|---|---|']
    lines += [f'| {cell(a["agent"], 60)} | {cell(a["role"], 40)} | {cell(a["skill_version"], 40) or "-"} | '
              f'{cell(a["model"], 80) or "-"} |' for a in report['agents']]
    return lines if report['agents'] else ['', '### Agents', '', 'None recorded.']


#: Where the run's flow stands, as a report says it.
OUTCOMES = {'running': 'under way', 'needs_human': 'waiting at a person', 'finished': 'finished'}


def _flow_lines(report: Mapping[str, Any]) -> list[str]:
    """The run's flow, step by step (what ran, what runs, what was not run yet and why); none without a flow."""
    flow = report.get('flow')
    if not flow:
        return []
    outcome = OUTCOMES.get(flow['outcome'], 'unknown')
    where = f' at {cell(flow["at"], 64)}' if flow.get('at') else ''
    lines = ['', '### Flow', '', f'Revision {flow["revision"]}: {outcome}{where}'
             + (f' ({cell(flow["reason"], 200)})' if flow.get('reason') else ''), '',
             '| Step | Kind | Status | Why |', '|---|---|---|---|']
    lines += [f'| {cell(step["title"] or step["step"], 80)} | {cell(step["type"], 20)} | '
              f'{cell(step["status"].replace("_", " "), 20)} | {cell(step["reason"], 200) or "-"} |'
              for step in flow['steps']]
    return lines


def _finding_lines(report: Mapping[str, Any]) -> list[str]:
    findings = report['findings']
    by_severity = ', '.join(f'{name} {count}' for name, count in sorted(findings['by_severity'].items())) or 'none'
    lines = ['', '### Findings', '', f'{findings["total"]} ({by_severity})'
             + (f'; {findings["skipped_lines"]} lines off the schema skipped' if findings['skipped_lines'] else '')]
    shown = findings['top']
    if shown:
        lines += ['', '| Severity | Where | Finding | Rule |', '|---|---|---|---|']
        lines += [f'| {f["severity"]} | {cell(f"{f["file"]}:{f["line"]}" if f["line"] else f["file"], 120)} | '
                  f'{cell(f["title"], 200)} | {cell(f["rule"], 60) or "-"} |' for f in shown]
    return lines


def _link_lines(run: Mapping[str, Any]) -> list[str]:
    """The issue the run was started from and its pull request (GitLab's merge request), each by its number and its
    address in code spans (as every other value: a report links, mentions and references nothing, so the PR
    report's description never cross-references the issue on the host), when the record has one."""
    lines: list[str] = []
    issue, pull = run.get('issue'), run.get('pull_request')
    if issue:
        given = '' if issue.get('verified') else ' (as given at the start, not checked on the host)'
        lines.append(f'- Issue: {cell(f"#{issue["number"]}", 20)} {cell(issue["url"], 300)}{given}')
    if pull:
        noun, mark = ('Merge request', '!') if pull['host'] == 'gitlab' else ('Pull request', '#')
        lines.append(f'- {noun}: {cell(f"{mark}{pull["number"]}", 20)} {cell(pull["url"], 300)}, '
                     f'{cell(pull["head"], 255)} into {cell(pull["base"], 255)}')
    return lines


def _learned_lines(report: Mapping[str, Any]) -> list[str]:
    """(8.00.00) A goal report's: each failure the learning loop took to the coach and what came of it."""
    if 'learned' not in report:
        return []
    lines = ['', '### What the agents learned', '']
    if not report['learned']:
        return [*lines, 'Nothing yet: the run\'s learning loop has taken no failure to the coach.']
    lines += ['| Failure | Coach | Lesson |', '|---|---|---|']
    lines += [f'| {cell(item["failure"], 120)} | '
              f'{cell(f"proposed v{item["proposed_version"]}" if item["proposed_version"] else item["coach"], 200)} | '
              f'{cell(item["lesson"], 120) or "-"} |' for item in report['learned']]
    return [*lines, '', 'A proposed version and a drafted lesson wait for an administrator.']


def _figure(line: Mapping[str, Any] | None) -> str:
    if line is None:
        return '-'
    rate = '-' if line['pass_rate'] is None else f'{line["pass_rate"]:.0%}'
    return (f'{cell(line["version"], 40)}: {rate} passed, {line["attempts"]} attempts, '
            f'{line["needs_human"]} at a person, ${cell(line["cost_usd"], 20)}')


def _improved_lines(report: Mapping[str, Any]) -> list[str]:
    """(8.00.00) A goal report's: each skill version against the role's newest earlier run."""
    if 'improved' not in report:
        return []
    lines = ['', '### What improved since the last run', '']
    if not report['improved']:
        return [*lines, 'No skill version ran in this run.']
    lines += ['| Role | This run | The last run | Note |', '|---|---|---|---|']
    lines += [f'| {cell(item["role"], 40)} | {_figure(item["now"])} | {_figure(item["before"])} | '
              f'{cell(item["note"], 80) or "-"} |' for item in report['improved']]
    return lines


def render_markdown(report: Mapping[str, Any], gate: GateRecord | None = None) -> str:
    run = report['run']
    states = ', '.join(f'{state} {count}' for state, count in sorted(report['tasks']['by_state'].items())) or 'none'
    lines = [
        f'## {TITLES[report["level"]]}: {cell(report["subject"], 80)} (v{report["version"]})', '',
        f'- Goal: {cell(run["goal"], 300) or "-"}', f'- Repository: {cell(run["repo"], 120) or "-"}',
        *_link_lines(run),
        f'- Flow: {cell(run["flow"], 80) or "-"}; run {cell(report["run_id"], 40)} ({cell(run["status"], 40) or "-"})',
        f'- Tasks: {states}', '',
        *_cost_lines(report), *_agent_lines(report), *_flow_lines(report), *_finding_lines(report),
        *_learned_lines(report), *_improved_lines(report),
    ]
    text = '\n'.join(lines) + '\n'
    return text + '\n' + gate.render_markdown() if report['level'] == 'pr' and gate is not None else text
