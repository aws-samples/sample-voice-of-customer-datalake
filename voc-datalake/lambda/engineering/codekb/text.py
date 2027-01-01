"""What the code knowledge base keeps of a repository's text: credentials and e-mail addresses masked.

The KB holds signatures, docstrings, names and paths, never bodies. Since an erasure by e-mail walks the
engineering rows (3g3-b), the KB must hold no e-mail address: ``kb_text`` is ``quality_gate.text.redact`` (the
credentials) plus an e-mail mask, standard library only so it runs in the images. The mask's pattern is
``shared.pii_redaction``'s (which imports boto3 and Powertools, not in the images); a test holds the two equal.
CODEOWNERS keeps ``@handles`` only (``knowledge/workspaces.py``).
"""
from __future__ import annotations

import re

from engineering.quality_gate.text import REDACTED, redact

EMAIL = '[EMAIL]'
#: shared.pii_redaction._EMAIL_RE, character for character (test_text.py holds them equal).
EMAIL_RE = re.compile(r"(?<![\w.%+-])[A-Za-z0-9_%+-][A-Za-z0-9.!$%'*+^_`{|}~-]*"
                      r'@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,24}\b')
#: Characters kept past the cut while masking, so a credential that crosses the cut is still masked whole.
_MARGIN = 512
_OPEN_KEY = re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----(?![\s\S]*-----END [A-Z ]*PRIVATE KEY-----)[\s\S]*\Z')
_CONTROL = re.compile(r'[\x00-\x08\x0b-\x1f\x7f]')


def unlisted(path: str) -> str:
    """Why a repository path is never listed in a KB ('' when it is): a name that is not UTF-8 (the KB's text is), or
    one holding an e-mail address (the KB holds none, so it stays outside the erasure walk)."""
    try:
        path.encode('utf-8')
    except UnicodeEncodeError:
        return 'bad_name'
    return 'email_in_path' if EMAIL_RE.search(path) else ''


def kb_text(text: str, limit: int) -> str:
    """``text`` as the KB stores it: credentials and e-mails masked, control characters dropped, at most
    ``limit`` characters (cut with an ellipsis). The mask runs before the cut, so a cut never leaves half a secret
    unmasked."""
    text = text[:limit + _MARGIN]   # the masks' cost grows faster than the text: never more than the cut needs
    # A key block the cut left without its END line is no whole block for redact's pattern: from its BEGIN on, all
    # of it goes.
    text = _OPEN_KEY.sub(REDACTED, text)
    masked = EMAIL_RE.sub(EMAIL, redact(text))
    clean = _CONTROL.sub('', masked).strip()
    return clean if len(clean) <= limit else clean[:max(0, limit - 1)] + '…'
