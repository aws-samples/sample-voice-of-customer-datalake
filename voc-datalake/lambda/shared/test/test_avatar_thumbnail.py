"""The avatars' 256 px thumbnails (shared/avatar_thumbnail.py, 8.00.00): keys beside the original, and the resize.

Standard library and Pillow only, so it also runs in a venv with Pillow alone; the resize cases skip without Pillow
(the gate's venv installs lambda/layers/signing-deps/requirements.txt, which pins it)."""
import sys
from io import BytesIO
from unittest.mock import patch

import pytest

from shared.avatar_thumbnail import (
    THUMBNAIL_PIXELS,
    is_thumbnail_of,
    make_thumbnail,
    thumbnail_key,
)

ORIGINAL = 'ws/ws_1/avatars/persona_1/0123456789abcdef01234567.jpeg'


class TestKeys:
    def test_the_thumbnail_sits_beside_its_original_under_the_same_persona_prefix(self):
        assert thumbnail_key(ORIGINAL, 'webp') == 'ws/ws_1/avatars/persona_1/0123456789abcdef01234567.thumb.webp'

    def test_a_key_without_an_extension_keeps_its_whole_name(self):
        assert thumbnail_key('avatars/p/abc', 'jpeg') == 'avatars/p/abc.thumb.jpeg'

    def test_a_thumbnail_is_told_from_its_original_in_any_format(self):
        assert is_thumbnail_of(thumbnail_key(ORIGINAL, 'webp'), ORIGINAL)
        assert is_thumbnail_of(thumbnail_key(ORIGINAL, 'jpeg'), ORIGINAL)
        assert not is_thumbnail_of(ORIGINAL, ORIGINAL)
        assert not is_thumbnail_of('ws/ws_1/avatars/persona_1/fedcba.thumb.webp', ORIGINAL)


class TestTheResize:
    @pytest.fixture
    def image(self):
        pil = pytest.importorskip('PIL.Image')

        def make(size: tuple[int, int], fmt: str = 'JPEG', mode: str = 'RGB') -> bytes:
            out = BytesIO()
            pil.new(mode, size, 'teal' if mode == 'RGB' else (0, 128, 128, 128)).save(out, format=fmt)
            return out.getvalue()
        return make

    def test_a_1536_px_avatar_becomes_256_px_and_far_smaller(self, image):
        from PIL import Image

        original = image((1536, 1536))
        thumbnail = make_thumbnail(original)

        assert thumbnail is not None
        assert thumbnail.image_format in {'webp', 'jpeg'}
        with Image.open(BytesIO(thumbnail.data)) as decoded:
            assert decoded.size == (THUMBNAIL_PIXELS, THUMBNAIL_PIXELS)
            assert decoded.format == thumbnail.image_format.upper()
        assert len(thumbnail.data) < len(original)

    def test_the_aspect_ratio_is_kept_and_a_png_with_alpha_is_flattened(self, image):
        from PIL import Image

        thumbnail = make_thumbnail(image((1536, 768), 'PNG', 'RGBA'))

        assert thumbnail is not None
        with Image.open(BytesIO(thumbnail.data)) as decoded:
            assert decoded.size == (256, 128)
            assert decoded.mode == 'RGB'

    def test_jpeg_where_the_build_has_no_webp(self, image):
        with patch('PIL.features.check', return_value=False):
            thumbnail = make_thumbnail(image((600, 600)))
        assert thumbnail is not None
        assert thumbnail.image_format == 'jpeg'
        assert thumbnail.data.startswith(b'\xff\xd8')

    def test_bytes_that_are_no_image_make_none(self):
        pytest.importorskip('PIL')
        assert make_thumbnail(b'not an image') is None

    @pytest.mark.parametrize('fmt', ['TIFF', 'GIF', 'BMP', 'WEBP'])
    def test_only_png_and_jpeg_are_decoded(self, image, fmt):
        # CVE-2026-137940 (.github/dependency-audit-ignore.json): its signed 32-bit pixels come from a TIFF, whose
        # decoder, like every one but PNG's and JPEG's, an avatar is never opened with.
        from PIL import features

        if fmt == 'WEBP' and not features.check('webp'):
            pytest.skip('this Pillow build has no WebP')
        assert make_thumbnail(image((64, 64), fmt)) is None

    def test_a_signed_32_bit_tiff_is_refused_before_any_pixel_is_read(self):
        Image = pytest.importorskip('PIL.Image')

        out = BytesIO()
        tiff = Image.new('I', (1, 1))
        tiff.putpixel((0, 0), -2147483648)
        tiff.save(out, format='TIFF')
        assert make_thumbnail(out.getvalue()) is None


def test_the_module_never_uses_imagemath():
    # The advisory's vulnerable code is ImageMath's integer divide and modulo: no import, name or attribute of the
    # module's code names it, so the thumbnail never reaches it.
    import ast
    from pathlib import Path

    import shared.avatar_thumbnail as module

    tree = ast.parse(Path(module.__file__).read_text(encoding='utf-8'))
    named = {alias.name.rsplit('.', 1)[-1] for node in ast.walk(tree) if isinstance(node, ast.Import | ast.ImportFrom)
             for alias in node.names}
    named |= {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    named |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    assert 'ImageMath' not in named
    assert not any(isinstance(node, ast.ImportFrom) and (node.module or '').endswith('ImageMath') for node in ast.walk(tree))


def test_without_pillow_there_is_no_thumbnail():
    with patch.dict(sys.modules, {'PIL': None}):
        assert make_thumbnail(b'\xff\xd8 anything') is None
