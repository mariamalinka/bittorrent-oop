import hashlib

import pytest

from bittorrent_oop.errors import HashMismatchError, ProtocolError
from bittorrent_oop.pieces import BLOCK_SIZE, Bitfield, Piece


def test_new_bitfield_is_empty():
    bf = Bitfield(10)
    assert bf.count() == 0
    assert not any(bf.has(i) for i in range(10))


def test_set_and_has():
    bf = Bitfield(10)
    bf.set(0)
    bf.set(9)
    assert bf.has(0)
    assert bf.has(9)
    assert not bf.has(1)
    assert bf.count() == 2


def test_set_twice_counts_once():
    bf = Bitfield(8)
    bf.set(3)
    bf.set(3)
    assert bf.count() == 1


def test_first_piece_is_highest_bit():
    bf = Bitfield(8)
    bf.set(0)
    assert bf.to_bytes() == b"\x80"


def test_from_bytes():
    bf = Bitfield.from_bytes(8, b"\xa4")  # 0b10100100
    assert [i for i in range(8) if bf.has(i)] == [0, 2, 5]


def test_round_trip():
    bf = Bitfield(13)
    for i in (0, 4, 12):
        bf.set(i)
    copy = Bitfield.from_bytes(13, bf.to_bytes())
    assert [i for i in range(13) if copy.has(i)] == [0, 4, 12]


def test_to_bytes_returns_copy():
    bf = Bitfield(8)
    data = bytearray(bf.to_bytes())
    data[0] = 0xFF
    assert bf.count() == 0


@pytest.mark.parametrize("index", [-1, 10])
def test_index_out_of_range(index):
    bf = Bitfield(10)
    with pytest.raises(IndexError):
        bf.has(index)
    with pytest.raises(IndexError):
        bf.set(index)


@pytest.mark.parametrize("data", [b"", b"\x00", b"\x00\x00\x00"])
def test_from_bytes_wrong_length(data):
    with pytest.raises(ProtocolError):
        Bitfield.from_bytes(10, data)


def test_from_bytes_spare_bits_set():
    with pytest.raises(ProtocolError):
        Bitfield.from_bytes(10, b"\x80\x01")  # bit 15 does not belong to any piece


# --- Piece ---

CONTENT = bytes(range(256)) * 160  # 40960 bytes → blocks of 16384, 16384, 8192


def make_piece(content: bytes = CONTENT, index: int = 3) -> Piece:
    return Piece(index, len(content), hashlib.sha1(content).digest())


def fill(piece: Piece, content: bytes = CONTENT) -> None:
    for offset, length in piece.missing_blocks():
        piece.add_block(offset, content[offset : offset + length])


def test_new_piece_missing_all_blocks():
    piece = make_piece()
    assert piece.missing_blocks() == [
        (0, BLOCK_SIZE),
        (BLOCK_SIZE, BLOCK_SIZE),
        (2 * BLOCK_SIZE, 8192),
    ]
    assert not piece.is_complete()
    assert not piece.verified


def test_small_piece_has_one_short_block():
    piece = make_piece(b"abc")
    assert piece.missing_blocks() == [(0, 3)]


def test_add_block_removes_it_from_missing():
    piece = make_piece()
    piece.add_block(BLOCK_SIZE, CONTENT[BLOCK_SIZE : 2 * BLOCK_SIZE])
    assert piece.missing_blocks() == [(0, BLOCK_SIZE), (2 * BLOCK_SIZE, 8192)]


def test_verify_success():
    piece = make_piece()
    fill(piece)
    piece.verify()
    assert piece.verified
    assert piece.data == CONTENT


def test_blocks_in_any_order():
    piece = make_piece()
    for offset, length in reversed(piece.missing_blocks()):
        piece.add_block(offset, CONTENT[offset : offset + length])
    piece.verify()
    assert piece.data == CONTENT


def test_verify_hash_mismatch():
    piece = make_piece()
    fill(piece, bytes(len(CONTENT)))  # wrong content, right length
    with pytest.raises(HashMismatchError) as exc_info:
        piece.verify()
    assert exc_info.value.index == 3
    assert not piece.verified
    assert len(piece.missing_blocks()) == 3  # blocks dropped, piece back to the pool


def test_piece_can_be_downloaded_again_after_mismatch():
    piece = make_piece()
    fill(piece, bytes(len(CONTENT)))
    with pytest.raises(HashMismatchError):
        piece.verify()
    fill(piece)
    piece.verify()
    assert piece.verified


def test_verify_incomplete_piece():
    piece = make_piece()
    with pytest.raises(ValueError):
        piece.verify()


def test_data_before_verify():
    piece = make_piece()
    fill(piece)
    with pytest.raises(ValueError):
        _ = piece.data


def test_verified_is_read_only():
    piece = make_piece()
    with pytest.raises(AttributeError):
        piece.verified = True


@pytest.mark.parametrize("offset", [-BLOCK_SIZE, 1, 100, 3 * BLOCK_SIZE])
def test_add_block_invalid_offset(offset):
    piece = make_piece()
    with pytest.raises(ProtocolError):
        piece.add_block(offset, b"x" * BLOCK_SIZE)


@pytest.mark.parametrize(
    ("offset", "length"),
    [
        (0, BLOCK_SIZE - 1),  # too short
        (0, BLOCK_SIZE + 1),  # too long
        (2 * BLOCK_SIZE, BLOCK_SIZE),  # last block must be 8192
    ],
)
def test_add_block_invalid_length(offset, length):
    piece = make_piece()
    with pytest.raises(ProtocolError):
        piece.add_block(offset, b"x" * length)
