"""The small copy of a persona avatar the app shows (8.00.00).

The image model writes a 1536 px avatar (about 1-2 MB), shown at 32-96 px: a page of personas downloaded tens of
megabytes. At generation the avatar is also stored as a 256 px WebP (JPEG where the Pillow build has no WebP) next
to the original, ``{original stem}.thumb.webp`` under the same persona prefix, so every sweep that lists the prefix
(a regeneration's, a persona's or project's delete, a workspace's delete) finds it with the original, and the
original is never overwritten (D1). Pillow ships in the projects and persona layer (lambda/layers/signing-deps); a
function without it makes no thumbnail and the original is shown, as before.

Standard library and Pillow only: no repo import, so the module is checked and tested with Pillow alone.
"""
from dataclasses import dataclass
from io import BytesIO
from typing import Final

#: The longest side of a thumbnail, in pixels: twice the largest avatar the app shows (96 px), for 2x screens.
THUMBNAIL_PIXELS: Final = 256
#: WebP quality (Pillow's scale, 0-100): 80 keeps a face sharp at 256 px at a few kilobytes.
THUMBNAIL_QUALITY: Final = 80
#: What a thumbnail key adds to its original's stem: ``avatars/p1/abc.jpeg`` -> ``avatars/p1/abc.thumb.webp``.
THUMBNAIL_MARK: Final = '.thumb.'
#: The only decoders an avatar is opened with: the image model writes PNG or JPEG (shared/avatar.py
#: ``_SUPPORTED_OUTPUT_FORMATS``), and any other bytes make no thumbnail. It keeps every other Pillow decoder out of
#: reach, the TIFF one among them, the source of the signed 32-bit (mode ``I``) pixels CVE-2026-137940
#: (GHSA-rr9w-vmjp-9cg9, ImageMath's integer divide and modulo) needs; this module never uses ImageMath either
#: (.github/dependency-audit-ignore.json).
DECODED_FORMATS: Final = ('PNG', 'JPEG')


@dataclass(frozen=True)
class Thumbnail:
    """A thumbnail's bytes and their format, ``webp`` or ``jpeg`` (the key's extension and the content type's)."""

    data: bytes
    image_format: str


def thumbnail_key(original_key: str, image_format: str) -> str:
    """The key of ``original_key``'s thumbnail in ``image_format``: the original's stem, ``.thumb.``, the format."""
    stem = original_key.rsplit('.', 1)[0] if '.' in original_key.rsplit('/', 1)[-1] else original_key
    return f'{stem}{THUMBNAIL_MARK}{image_format}'


def is_thumbnail_of(key: str, original_key: str) -> bool:
    """True when ``key`` is a thumbnail of ``original_key`` (in any format)."""
    return key.startswith(thumbnail_key(original_key, ''))


def make_thumbnail(image_data: bytes) -> Thumbnail | None:
    """``image_data`` scaled to at most THUMBNAIL_PIXELS on its longest side, as WebP (JPEG without WebP support).

    None when Pillow is not on this function, or the bytes are no PNG or JPEG image (DECODED_FORMATS): the caller
    keeps the original alone. Never raises for a bad image."""
    try:
        from PIL import Image, UnidentifiedImageError, features
    except ImportError:  # the function carries no Pillow layer: no thumbnail
        return None
    try:
        with Image.open(BytesIO(image_data), formats=DECODED_FORMATS) as source:
            source.thumbnail((THUMBNAIL_PIXELS, THUMBNAIL_PIXELS), Image.Resampling.LANCZOS)
            image = source.convert('RGB')
    except (UnidentifiedImageError, OSError, ValueError):
        return None
    image_format = 'webp' if features.check('webp') else 'jpeg'
    out = BytesIO()
    image.save(out, format=image_format.upper(), quality=THUMBNAIL_QUALITY)
    return Thumbnail(out.getvalue(), image_format)
