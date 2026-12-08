import hashlib

import pytest

from bittorrent_oop.bencode import encode

_REMOVE = object()


def build_torrent(
    content: bytes,
    piece_length: int = 16,
    announce: bytes = b"http://tracker.test/announce",
    info_changes: dict | None = None,
) -> bytes:
    """Build bencoded .torrent bytes describing `content`."""
    pieces = b"".join(
        hashlib.sha1(content[i : i + piece_length]).digest()
        for i in range(0, len(content), piece_length)
    )
    info = {
        b"name": b"file.bin",
        b"length": len(content),
        b"piece length": piece_length,
        b"pieces": pieces,
    }
    for key, value in (info_changes or {}).items():
        if value is _REMOVE:
            info.pop(key, None)
        else:
            info[key] = value
    return encode({b"announce": announce, b"info": info})


@pytest.fixture
def make_torrent():
    """Fixture giving tests access to build_torrent."""
    return build_torrent


@pytest.fixture
def remove():
    """Marker used in info_changes to delete a field."""
    return _REMOVE
