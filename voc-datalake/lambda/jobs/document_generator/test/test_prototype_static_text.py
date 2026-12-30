"""A prototype's visible words live in its markup (8.00.00 fix, seen live on a workspace agent's rebuild).

Everything that reads a prototype for a model or a person who is not looking at it (the agents' persona review and
final review, ``agents/artifacts.py`` ``visible_text``; the outline, ``shared/prototype_outline.py``, which the
assistant, the walkthrough draft and the Validate test script read) reads its HTML without running its scripts. A
rebuild that filled every button from a translation table at load time read as "most buttons are unlabelled" to
all three personas, who blocked a prototype that worked in a browser. The builder's system prompt, used by a build,
a rebuild and a draft alike, asks for the text in the markup.
"""
from jobs.document_generator import handler as H
from shared.prototype_outline import outline_of

RULE = ('Write every visible word (headings, labels, button text, placeholders, content) in the HTML markup itself: '
        'scripts show, hide and update screens but never fill in text the markup leaves empty')

SCRIPT_FILLED = ('<html><body><section id="orders"><button data-k="claim"></button></section>'
                 '<script>const T={claim:"Report a missing order"};document.querySelectorAll("[data-k]")'
                 '.forEach(b=>{b.textContent=T[b.dataset.k]})</script></body></html>')
IN_MARKUP = '<html><body><section id="orders"><button>Report a missing order</button></section></body></html>'


def _lines(html: str) -> list[str]:
    return [line for screen in outline_of(html)['screens'] for line in screen['headings'] + screen['text']]


def test_text_a_script_fills_in_is_invisible_to_every_reader_of_the_markup():
    assert 'Report a missing order' not in ' '.join(_lines(SCRIPT_FILLED))
    assert 'Report a missing order' in _lines(IN_MARKUP)


def test_the_builder_asks_for_every_visible_word_in_the_markup():
    # A build, a rebuild, a draft and an incorporation all start from this system prompt (draft and incorporation
    # append their output rules to it), so the one rule reaches each of them.
    assert RULE in H.PROTOTYPE_HTML_SYSTEM_PROMPT
