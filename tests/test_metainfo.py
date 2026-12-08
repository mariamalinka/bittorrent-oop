import hashlib

import pytest

from bittorrent_oop.bencode import decode, encode
from bittorrent_oop.errors import MetainfoError
from bittorrent_oop.metainfo import Metainfo

CONTENT = bytes(range(100))  # 100 bytes, piece length 16 → 7 pieces, last one 4 bytes


# --- valid torrent ---


def test_reads_basic_fields(make_torrent):
    m = Metainfo(make_torrent(CONTENT))
    assert m.announce == "http://tracker.test/announce"
    assert m.name == "file.bin"
    assert m.length == 100
    assert m.piece_length == 16


def test_piece_hashes(make_torrent):
    m = Metainfo(make_torrent(CONTENT))
    assert m.num_pieces == 7
    assert m.piece_hashes[0] == hashlib.sha1(CONTENT[0:16]).digest()
    assert m.piece_hashes[6] == hashlib.sha1(CONTENT[96:100]).digest()


def test_piece_size(make_torrent):
    m = Metainfo(make_torrent(CONTENT))
    assert m.piece_size(0) == 16
    assert m.piece_size(6) == 4


def test_piece_size_when_length_divides_evenly(make_torrent):
    m = Metainfo(make_torrent(bytes(96)))
    assert m.num_pieces == 6
    assert m.piece_size(5) == 16


@pytest.mark.parametrize("index", [-1, 7])
def test_piece_size_out_of_range(make_torrent, index):
    m = Metainfo(make_torrent(CONTENT))
    with pytest.raises(IndexError):
        m.piece_size(index)


def test_info_hash(make_torrent):
    data = make_torrent(CONTENT)
    info = decode(data)[b"info"]
    assert Metainfo(data).info_hash == hashlib.sha1(encode(info)).digest()


def test_info_hash_ignores_announce(make_torrent):
    a = Metainfo(make_torrent(CONTENT, announce=b"http://a/"))
    b = Metainfo(make_torrent(CONTENT, announce=b"http://b/"))
    assert a.info_hash == b.info_hash


def test_info_hash_changes_with_info(make_torrent):
    a = Metainfo(make_torrent(CONTENT))
    b = Metainfo(make_torrent(CONTENT, info_changes={b"name": b"other.bin"}))
    assert a.info_hash != b.info_hash


@pytest.mark.parametrize(
    "field",
    ["announce", "name", "length", "piece_length", "piece_hashes", "info_hash"],
)
def test_fields_are_read_only(make_torrent, field):
    m = Metainfo(make_torrent(CONTENT))
    with pytest.raises(AttributeError):
        setattr(m, field, "changed")


# --- from_file ---


def test_from_file(make_torrent, tmp_path):
    path = tmp_path / "test.torrent"
    path.write_bytes(make_torrent(CONTENT))
    assert Metainfo.from_file(path).length == 100


def test_from_file_missing(tmp_path):
    with pytest.raises(MetainfoError):
        Metainfo.from_file(tmp_path / "missing.torrent")


# --- invalid torrents ---


@pytest.mark.parametrize(
    "data",
    [
        b"not bencode",
        b"i42e",  # not a dictionary
        b"de",  # missing announce and info
        b"d8:announce3:urle",  # missing info
        b"d8:announcei1e4:infodee",  # announce has wrong type
    ],
)
def test_invalid_top_level(data):
    with pytest.raises(MetainfoError):
        Metainfo(data)


@pytest.mark.parametrize(
    "changes",
    [
        {b"files": []},  # multi-file torrent
        {b"length": b"100"},  # wrong type
        {b"piece length": b"16"},  # wrong type
        {b"name": 5},  # wrong type
        {b"pieces": 5},  # wrong type
        {b"length": 0},  # not positive
        {b"piece length": 0},  # not positive
        {b"pieces": b"x" * 21},  # not a multiple of 20
        {b"pieces": b"x" * 120},  # 6 hashes instead of 7
        {b"name": b"\xff\xfe"},  # not valid UTF-8
    ],
)
def test_invalid_info(make_torrent, changes):
    with pytest.raises(MetainfoError):
        Metainfo(make_torrent(CONTENT, info_changes=changes))


@pytest.mark.parametrize("field", [b"name", b"length", b"piece length", b"pieces"])
def test_missing_info_field(make_torrent, remove, field):
    with pytest.raises(MetainfoError):
        Metainfo(make_torrent(CONTENT, info_changes={field: remove}))
