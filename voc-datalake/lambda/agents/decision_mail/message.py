"""The decision email's words: the agent's name, the step that waits, the link to the agent's runs, and why the person
gets it (turn it off in Account). No review, no customer data, no model output, no reason text the run wrote: only the
names an admin gave the agent and the step, in the person's language (one of the 9 UI languages, English otherwise).

The names are an admin's words in an email the deployment signs, so each is one plain line (shared/member_notice.py
``one_line``) and never shown when it reads as a link or an address (``shown_name``: the agent's id instead, the step
left out), so the link to the run is the one address in the email. The link is the app's own path for the agent's
runs (frontend/src/pages/Agents/agentsPaths.ts ``agentPath(id, 'runs')``, which opens the newest run: the waiting
one), under the scope's address stored with the opt-in (``/workspace/{slug}`` inside a workspace).
"""
from __future__ import annotations

import html
from collections.abc import Mapping
from typing import Final

from shared import outbound_mail
from shared.agents_store import is_agent_id
from shared.member_notice import APP_NAME, one_line, shown_name
from shared.outbound_mail import ACCENT, MUTED, TEXT

#: At most this many characters of a name (an ellipsis ends a longer one).
MAX_NAME_CHARS: Final = 80

#: The email's fixed words, per UI language (``{agent}`` and ``{step}`` filled in).
LABELS: Final[Mapping[str, Mapping[str, str]]] = {
    'en': {'subject': 'Agent "{agent}" needs your decision', 'body': 'The agent "{agent}" stopped and waits for a decision.',
           'step': 'Waiting at: {step}', 'open': 'Open the run',
           'why': 'You get this email because you turned on agent decision emails. Turn them off in Account → Preferences.'},
    'es': {'subject': 'El agente "{agent}" necesita tu decisión', 'body': 'El agente "{agent}" se detuvo y espera una decisión.',
           'step': 'En espera en: {step}', 'open': 'Abrir la ejecución',
           'why': 'Recibes este correo porque activaste los correos de decisiones de agentes. Desactívalos en Cuenta → Preferencias.'},
    'fr': {'subject': "L'agent \"{agent}\" attend votre décision", 'body': "L'agent \"{agent}\" s'est arrêté et attend une décision.",
           'step': 'En attente à : {step}', 'open': "Ouvrir l'exécution",
           'why': "Vous recevez cet e-mail car vous avez activé les e-mails de décision des agents. Désactivez-les dans Compte → Préférences."},
    'de': {'subject': 'Agent "{agent}" braucht Ihre Entscheidung', 'body': 'Der Agent "{agent}" hat angehalten und wartet auf eine Entscheidung.',
           'step': 'Wartet bei: {step}', 'open': 'Lauf öffnen',
           'why': 'Sie erhalten diese E-Mail, weil Sie E-Mails zu Agent-Entscheidungen aktiviert haben. Deaktivieren Sie sie unter Konto → Einstellungen.'},
    'pt': {'subject': 'O agente "{agent}" precisa da sua decisão', 'body': 'O agente "{agent}" parou e aguarda uma decisão.',
           'step': 'Aguardando em: {step}', 'open': 'Abrir a execução',
           'why': 'Você recebe este e-mail porque ativou os e-mails de decisão de agentes. Desative-os em Conta → Preferências.'},
    'ja': {'subject': 'エージェント「{agent}」があなたの判断を待っています', 'body': 'エージェント「{agent}」が停止し、判断を待っています。',
           'step': '待機中のステップ: {step}', 'open': '実行を開く',
           'why': 'エージェントの判断メールをオンにしているため、このメールが届いています。アカウント → 設定でオフにできます。'},
    'zh': {'subject': '智能体"{agent}"需要您的决定', 'body': '智能体"{agent}"已暂停并在等待决定。',
           'step': '等待步骤: {step}', 'open': '打开运行',
           'why': '您收到此邮件是因为您开启了智能体决定邮件。可在 账户 → 偏好设置 中关闭。'},
    'ko': {'subject': '에이전트 "{agent}"에 결정이 필요합니다', 'body': '에이전트 "{agent}"이(가) 멈추고 결정을 기다리고 있습니다.',
           'step': '대기 중인 단계: {step}', 'open': '실행 열기',
           'why': '에이전트 결정 이메일을 켜 두셨기 때문에 이 메일을 받으셨습니다. 계정 → 환경설정에서 끌 수 있습니다.'},
    'pl': {'subject': 'Agent "{agent}" czeka na Twoją decyzję', 'body': 'Agent "{agent}" zatrzymał się i czeka na decyzję.',
           'step': 'Oczekuje na: {step}', 'open': 'Otwórz przebieg',
           'why': 'Otrzymujesz tę wiadomość, ponieważ włączono e-maile o decyzjach agentów. Wyłącz je w Konto → Preferencje.'},
}


def _short(value: str) -> str:
    return value if len(value) <= MAX_NAME_CHARS else f'{value[:MAX_NAME_CHARS - 1]}…'


def agent_label(name: object, agent_id: str) -> str:
    """The agent as the email names it: its name as one plain line, or its id when that is empty or link-like."""
    return _short(shown_name(name if isinstance(name, str) else '', agent_id))


def step_label(title: object) -> str:
    """The waiting step's title as one plain line; '' when it is empty or reads as a link (then no step line)."""
    clean = one_line(title) if isinstance(title, str) else ''
    return '' if not clean or shown_name(clean, '') == '' else _short(clean)


def runs_link(site_url: str, agent_id: str) -> str:
    """``{site_url}/agents/{agent_id}/runs``; ValueError for an id the platform cannot make or a non-https address."""
    if not is_agent_id(agent_id):
        raise ValueError('not an agent id')
    if not site_url.startswith('https://'):
        raise ValueError('not an https address')
    return f'{site_url.rstrip("/")}/agents/{agent_id}/runs'


def _text(words: Mapping[str, str], agent: str, step: str, link: str) -> str:
    lines = [words['body'].format(agent=agent), '']
    if step:
        lines += [words['step'].format(step=step), '']
    lines += [f"{words['open']}: {link}", '', words['why'], '', '--', APP_NAME, '']
    return '\n'.join(lines)


def _html(words: Mapping[str, str], agent: str, step: str, link: str, language: str) -> str:
    esc = html.escape
    step_line = f'<p>{esc(words["step"].format(step=step))}</p>' if step else ''
    return (
        f'<!DOCTYPE html><html lang="{esc(language, quote=True)}">'
        f'<body style="font-family:system-ui,sans-serif;line-height:1.5;color:{TEXT}">'
        f'<p>{esc(words["body"].format(agent=agent))}</p>{step_line}'
        f'<p><a href="{esc(link, quote=True)}" style="display:inline-block;padding:10px 18px;border-radius:8px;'
        f'background:{ACCENT};color:#ffffff;text-decoration:none">{esc(words["open"])}</a></p>'
        f'<p style="font-size:12px;color:{MUTED}">{esc(words["why"])}</p>'
        '</body></html>'
    )


def decision_email(*, to: str, language: str, agent_name: object, agent_id: str, step_title: object,
                   site_url: str) -> outbound_mail.SimpleEmail:
    """The email to ``to`` (pure). ValueError when the link cannot be made (``runs_link``)."""
    shown = language if language in LABELS else 'en'
    words = LABELS[shown]
    agent, step = agent_label(agent_name, agent_id), step_label(step_title)
    link = runs_link(site_url, agent_id)
    return outbound_mail.SimpleEmail(
        to=to, subject=f"{APP_NAME} - {words['subject'].format(agent=agent)}",
        text=_text(words, agent, step, link), html=_html(words, agent, step, link, shown), sender_name=APP_NAME)
