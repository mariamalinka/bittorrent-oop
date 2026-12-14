"""Pieces, blocks and bitfields."""

import hashlib

from .errors import HashMismatchError, ProtocolError

BLOCK_SIZE = 16 * 1024


class Bitfield:
    """Set of piece indices a peer has, packed one bit per piece."""

    def __init__(self, num_pieces: int) -> None:
        self._num_pieces = num_pieces
        self._bits = bytearray((num_pieces + 7) // 8)

    @classmethod
    def from_bytes(cls, num_pieces: int, data: bytes) -> "Bitfield":
        bitfield = cls(num_pieces)
        expected = len(bitfield._bits)
        if len(data) != expected:
            raise ProtocolError(f"Bitfield should have {expected} bytes, got {len(data)}")
        bitfield._bits = bytearray(data)
        for index in range(num_pieces, expected * 8):
            if bitfield._get_bit(index):
                raise ProtocolError("Bitfield has spare bits set")
        return bitfield

    def _get_bit(self, index: int) -> bool:
        """Return the bit for `index` without checking the range."""
        byte_index = index // 8
        mask = 1 << (7 - index % 8)
        return self._bits[byte_index] & mask != 0

    def _check_index(self, index: int) -> None:
        """Raise IndexError if `index` is not a valid piece index."""
        if not 0 <= index < self._num_pieces:
            raise IndexError(f"Piece index {index} out of range")

    def has(self, index: int) -> bool:
        """Return True if the piece at `index` is present."""
        self._check_index(index)
        return self._get_bit(index)

    def set(self, index: int) -> None:
        """Mark the piece at `index` as present."""
        self._check_index(index)
        byte_index = index // 8
        mask = 1 << (7 - index % 8)
        self._bits[byte_index] |= mask

    def count(self) -> int:
        """Return how many pieces are present."""
        return sum(self._get_bit(i) for i in range(self._num_pieces))

    def to_bytes(self) -> bytes:
        """Return the bitfield as bytes, ready to send to a peer."""
        return bytes(self._bits)


class Piece:
    """One piece of the file, downloaded in 16 KiB blocks."""

    def __init__(self, index: int, size: int, expected_hash: bytes) -> None:
        self._index = index
        self._size = size
        self._expected_hash = expected_hash
        self._blocks: dict[int, bytes] = {}
        self._verified = False

    @property
    def index(self) -> int:
        """Piece number in the file."""
        return self._index

    @property
    def size(self) -> int:
        """Piece size in bytes."""
        return self._size

    @property
    def verified(self) -> bool:
        """True once verify() confirmed the SHA-1 hash."""
        return self._verified

    def _block_length(self, offset: int) -> int:
        """Length of the block starting at `offset`."""
        return min(BLOCK_SIZE, self._size - offset)

    def missing_blocks(self) -> list[tuple[int, int]]:
        """Return (offset, length) of every block not received yet."""
        return [
            (offset, self._block_length(offset))
            for offset in range(0, self._size, BLOCK_SIZE)
            if offset not in self._blocks
        ]

    def add_block(self, offset: int, data: bytes) -> None:
        """Store a block received from a peer."""
        if offset % BLOCK_SIZE != 0 or not 0 <= offset < self._size:
            raise ProtocolError(f"Invalid block offset {offset} in piece {self._index}")
        if len(data) != self._block_length(offset):
            raise ProtocolError(f"Invalid block length {len(data)} at offset {offset}")
        self._blocks[offset] = data

    def is_complete(self) -> bool:
        """Return True when all blocks have been received."""
        return not self.missing_blocks()

    def _assemble(self) -> bytes:
        """Join blocks in offset order."""
        return b"".join(self._blocks[offset] for offset in sorted(self._blocks))

    def verify(self) -> None:
        """Check the SHA-1 hash; on mismatch drop all blocks and raise."""
        if not self.is_complete():
            raise ValueError(f"Piece {self._index} is not complete")
        if hashlib.sha1(self._assemble()).digest() == self._expected_hash:
            self._verified = True
        else:
            self._blocks.clear()
            raise HashMismatchError(self._index)

    @property
    def data(self) -> bytes:
        """Piece content; available only after successful verification."""
        if not self._verified:
            raise ValueError(f"Piece {self._index} is not verified")
        return self._assemble()
