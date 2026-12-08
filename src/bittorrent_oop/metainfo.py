"""Parsing of single-file .torrent metainfo."""

import hashlib
from pathlib import Path

from .bencode import decode, encode
from .errors import BencodeError, MetainfoError

HASH_LENGTH = 20


def _require(source: dict, key: bytes, expected_type: type) -> object:
    """Return source[key], checking that it exists and has the expected type."""
    if key not in source:
        raise MetainfoError(f"Missing required field {key.decode()!r}")
    value = source[key]
    if not isinstance(value, expected_type):
        raise MetainfoError(f"Field {key.decode()!r} has wrong type")
    return value


def _to_text(value: bytes, field: str) -> str:
    """Decode a UTF-8 field into text."""
    try:
        return value.decode("utf-8")
    except UnicodeDecodeError as e:
        raise MetainfoError(f"Field {field!r} is not valid UTF-8") from e


class Metainfo:
    """Metadata of a single-file torrent."""

    def __init__(self, data: bytes) -> None:
        try:
            raw = decode(data)
        except BencodeError as e:
            raise MetainfoError("Torrent file is not valid bencode") from e

        if not isinstance(raw, dict):
            raise MetainfoError("Torrent file must be a dictionary")

        announce = _require(raw, b"announce", bytes)
        info = _require(raw, b"info", dict)

        if b"files" in info:
            raise MetainfoError("Multi-file torrents are not supported")

        name = _require(info, b"name", bytes)
        length = _require(info, b"length", int)
        piece_length = _require(info, b"piece length", int)
        pieces = _require(info, b"pieces", bytes)

        if length <= 0:
            raise MetainfoError("Field 'length' must be positive")
        if piece_length <= 0:
            raise MetainfoError("Field 'piece length' must be positive")

        if len(pieces) % HASH_LENGTH != 0:
            raise MetainfoError("Field 'pieces' length must be a multiple of 20")
        hashes = [pieces[i : i + HASH_LENGTH] for i in range(0, len(pieces), HASH_LENGTH)]
        expected = (length + piece_length - 1) // piece_length
        if len(hashes) != expected:
            raise MetainfoError(f"Expected {expected} piece hashes, got {len(hashes)}")

        self._announce = _to_text(announce, "announce")
        self._name = _to_text(name, "name")
        self._length = length
        self._piece_length = piece_length
        self._piece_hashes = tuple(hashes)
        self._info_hash = hashlib.sha1(encode(info)).digest()

    @classmethod
    def from_file(cls, path: str | Path) -> "Metainfo":
        """Load metainfo from a .torrent file on disk."""
        try:
            data = Path(path).read_bytes()
        except OSError as e:
            raise MetainfoError(f"Cannot read torrent file: {path}") from e
        return cls(data)

    @property
    def announce(self) -> str:
        """Tracker URL."""
        return self._announce

    @property
    def name(self) -> str:
        """Suggested file name."""
        return self._name

    @property
    def length(self) -> int:
        """File size in bytes."""
        return self._length

    @property
    def piece_length(self) -> int:
        """Nominal piece size in bytes."""
        return self._piece_length

    @property
    def piece_hashes(self) -> tuple[bytes, ...]:
        """SHA-1 hash of every piece."""
        return self._piece_hashes

    @property
    def info_hash(self) -> bytes:
        """SHA-1 of the bencoded info dictionary."""
        return self._info_hash

    @property
    def num_pieces(self) -> int:
        """Number of pieces."""
        return len(self._piece_hashes)

    def piece_size(self, index: int) -> int:
        """Size in bytes of the piece at the given index."""
        if not 0 <= index < self.num_pieces:
            raise IndexError(f"Piece index {index} out of range")
        if index == self.num_pieces - 1:
            return self._length - self._piece_length * index
        return self._piece_length
