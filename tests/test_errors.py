import pytest

from bittorrent_oop.errors import (
    BencodeError,
    HashMismatchError,
    MetainfoError,
    ProtocolError,
    StorageError,
    TorrentError,
    TrackerError,
)


@pytest.mark.parametrize(
    "error_class",
    [
        BencodeError,
        MetainfoError,
        ProtocolError,
        TrackerError,
        StorageError,
        HashMismatchError,
    ],
)
def test_inherits_from_torrent_error(error_class):
    assert issubclass(error_class, TorrentError)


def test_caught_as_torrent_error():
    with pytest.raises(TorrentError):
        raise MetainfoError("missing 'info' key")


def test_hash_mismatch_stores_index():
    with pytest.raises(HashMismatchError) as exc_info:
        raise HashMismatchError(7)
    assert exc_info.value.index == 7


def test_hash_mismatch_message():
    error = HashMismatchError(7)
    assert "7" in str(error)
