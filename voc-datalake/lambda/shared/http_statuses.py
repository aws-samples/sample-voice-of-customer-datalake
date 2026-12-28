"""HTTP statuses several readers of web pages judge the same way (standard library only)."""
from typing import Final

#: An unknown route's or row's answer text.
NOT_FOUND_MESSAGE: Final = 'Not found'

#: The page does not exist (404 Not Found, 410 Gone): not a block, and not worth retrying as is.
NOT_FOUND_STATUSES: Final = frozenset({404, 410})
