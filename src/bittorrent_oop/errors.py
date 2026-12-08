class TorrentError(Exception):
    """Base package error."""


class BencodeError(TorrentError):
    """Invalid bencode data."""


class MetainfoError(TorrentError):
    """Invalid torrent file."""


class ProtocolError(TorrentError):
    """Peer protocol violation."""


class TrackerError(TorrentError):
    """Tracker request failed."""


class StorageError(TorrentError):
    """Data storage failed."""


class HashMismatchError(TorrentError):
    """Piece hash mismatch."""

    def __init__(self, index: int) -> None:
        self.index = index
        super().__init__(f"Piece {index} failed SHA-1 verification")
