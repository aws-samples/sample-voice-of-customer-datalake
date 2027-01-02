"""Read a run artifact's text for reviewers (persona panel, final review).

Visibility is always decided by the projects route first: the document must be
listed in ``POST /projects/{id}/chat-context`` as the agent. Text documents come
back from that same call; a prototype's HTML is then read from its S3 key
(``shared.prototypes.prototype_s3_key``) and reduced to its visible text plus
structure hints, which is what a persona can react to; a reviewer that judges its
design (the final review) reads its source with its CSS instead (``design_source``).

The text comes back whole (8.00.00: it was cut at 30,000 characters): each reader shares its own prompt's budget out
(``agents.llm.prompt_budget``) and says so when one document passes it.
"""
from __future__ import annotations

import os
from html.parser import HTMLParser

from agents import principal, store
from agents.fields import dict_field
from shared.aws import get_s3_client
from shared.prototypes import prototype_s3_key

_SKIPPED_TAGS = frozenset({'script', 'style', 'noscript', 'svg'})
_BLOCK_TAGS = frozenset({'h1', 'h2', 'h3', 'h4', 'button', 'a', 'label', 'li', 'p', 'section',
                         'nav', 'header', 'footer', 'form', 'input', 'div'})


class ArtifactUnavailable(Exception):
    """The artifact is missing, not visible to the agent, or unreadable."""


class _VisibleText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in _SKIPPED_TAGS:
            self._skip += 1
        elif tag in _BLOCK_TAGS:
            self.parts.append('\n')
            if tag in ('button', 'input'):
                label = dict(attrs).get('placeholder') or dict(attrs).get('aria-label') or ''
                self.parts.append(f'[{tag}] {label}'.strip())

    def handle_endtag(self, tag):
        if tag in _SKIPPED_TAGS and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.parts.append(data.strip())


def visible_text(html: str) -> str:
    parser = _VisibleText()
    parser.feed(html)
    lines = [' '.join(line.split()) for line in ' '.join(parser.parts).split('\n')]
    return '\n'.join(line for line in lines if line)


class _DesignSource(HTMLParser):
    """The HTML as written, its scripts and comments left out: the markup, the ``<style>`` blocks, the inline
    ``style`` attributes, the classes and the font links are kept verbatim."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.parts: list[str] = []
        self._script = 0

    def handle_starttag(self, tag, attrs):
        del attrs  # the raw start tag (get_starttag_text) keeps them as written
        if tag == 'script':
            self._script += 1
        elif not self._script:
            self.parts.append(self.get_starttag_text() or '')

    def handle_startendtag(self, tag, attrs):
        del attrs  # as handle_starttag
        if not self._script and tag != 'script':
            self.parts.append(self.get_starttag_text() or '')

    def handle_endtag(self, tag):
        if tag == 'script':
            self._script = max(self._script - 1, 0)
        elif not self._script:
            self.parts.append(f'</{tag}>')

    def handle_data(self, data):
        if not self._script:
            self.parts.append(data)

    def handle_entityref(self, name):
        if not self._script:
            self.parts.append(f'&{name};')

    def handle_charref(self, name):
        if not self._script:
            self.parts.append(f'&#{name};')

    def handle_decl(self, decl):
        self.parts.append(f'<!{decl}>')


def design_source(html: str) -> str:
    """A prototype's HTML source for a reviewer that judges its design (8.00.00): its CSS and markup as written (the
    colours, fonts and tokens it uses), without its scripts or comments; blank lines folded."""
    parser = _DesignSource()
    parser.feed(html)
    parser.close()
    lines = [line.rstrip() for line in ''.join(parser.parts).splitlines()]
    return '\n'.join(line for line in lines if line.strip())


def _listed(context: dict, document_id: str) -> dict | None:
    for document in context.get('documents') or []:
        if isinstance(document, dict) and document.get('document_id') == document_id:
            return document
    return None


def load_text(project_id: str, document_id: str, claims: dict[str, str], *,
              design: bool = False) -> tuple[str, str]:
    """``(document_type, text)`` for one document the agent can view. ``design``: a prototype as its HTML source
    with its CSS (``design_source``), for a reviewer that judges its design; else its visible text."""
    context = principal.chat_context(project_id, claims, [document_id])
    document = _listed(context, document_id)
    if document is None:
        raise ArtifactUnavailable('document not found in the project')
    document_type = str(document.get('document_type') or '')
    sk = str(document.get('sk'))
    if document_type == 'prototype' or sk.startswith('PROTOTYPE#'):
        bucket = os.environ.get('RAW_DATA_BUCKET', '')
        reader = design_source if design else visible_text
        try:
            key = prototype_s3_key(project_id, document_id, workspace=store.bound_scope())
            body = get_s3_client().get_object(Bucket=bucket, Key=key)['Body']
            return 'prototype', reader(body.read().decode('utf-8', errors='replace'))
        except Exception as exc:
            raise ArtifactUnavailable('prototype HTML could not be read') from exc
    content = document.get('content')
    if not isinstance(content, str) or not content.strip():
        raise ArtifactUnavailable('document has no content')
    return document_type or 'document', content


def personas_of(project_id: str, claims: dict[str, str]) -> tuple[str, list[dict]]:
    """``(project_name, personas)`` the agent can view in ``project_id``."""
    context = principal.chat_context(project_id, claims, [])
    project = dict_field(context, 'project')
    personas = [p for p in context.get('personas') or [] if isinstance(p, dict) and p.get('persona_id')]
    return str(project.get('name') or 'research project'), personas
