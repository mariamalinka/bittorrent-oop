import pytest

from bittorrent_oop.bencode import decode, encode
from bittorrent_oop.errors import BencodeError


#integers

@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (b"i42e", 42),
        (b"i0e", 0),
        (b"i-3e", -3),
    ],
)
def test_decode_integer(data, expected):
    assert decode(data) == expected


@pytest.mark.parametrize(
    "data",
    [
        b"ie",      # empty
        b"i42",     # missing 'e'
        b"i4xe",    # not a number
        b"i03e",    # leading zero
        b"i-0e",    # negative zero
        b"i-e",     # minus only
        b"i+5e",    # plus sign
    ],
)
def test_decode_invalid_integer(data):
    with pytest.raises(BencodeError):
        decode(data)


#byte strings

@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (b"4:spam", b"spam"),
        (b"0:", b""),
        (b"3:a:e", b"a:e"),  # ':' and 'e' inside the string
    ],
)
def test_decode_bytes(data, expected):
    assert decode(data) == expected


@pytest.mark.parametrize(
    "data",
    [
        b"5:spam",   # too short
        b"4spam",    # missing ':'
        b"4x:spam",  # invalid length
    ],
)
def test_decode_invalid_bytes(data):
    with pytest.raises(BencodeError):
        decode(data)

# lists

@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (b"le", []),
        (b"l4:spami42ee", [b"spam", 42]),
        (b"li1eli2eee", [1, [2]]),  # nested
    ],
)
def test_decode_list(data, expected):
    assert decode(data) == expected


def test_decode_list_missing_end():
    with pytest.raises(BencodeError):
        decode(b"l4:spam")

#dictionaries

@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (b"de", {}),
        (b"d3:cow3:mooe", {b"cow": b"moo"}),
        (b"d3:cow3:moo4:spami42ee", {b"cow": b"moo", b"spam": 42}),
        (b"d4:infod6:lengthi5eee", {b"info": {b"length": 5}}),  # nested dict
        (b"d4:listli1ei2eee", {b"list": [1, 2]}),               # list as value
    ],
)
def test_decode_dict(data, expected):
    assert decode(data) == expected


@pytest.mark.parametrize(
    "data",
    [
        b"di1ei2ee",      # integer as key
        b"dli1ee3:cowe",  # list as key
        b"d3:cow3:moo",   # missing 'e'
        b"d3:cowe",       # key without value
    ],
)
def test_decode_invalid_dict(data):
    with pytest.raises(BencodeError):
        decode(data)


def test_decode_torrent_like_structure():
    data = (
        b"d8:announce15:http://tracker/"
        b"4:infod6:lengthi1024e4:name8:file.bin12:piece lengthi256eee"
    )
    result = decode(data)
    assert result[b"announce"] == b"http://tracker/"
    assert result[b"info"][b"name"] == b"file.bin"
    assert result[b"info"][b"length"] == 1024

#general

@pytest.mark.parametrize(
    "data",
    [
        b"",         # empty input
        b"x",        # unknown type
        b"i1ei2e",   # trailing data
    ],
)
def test_decode_invalid_input(data):
    with pytest.raises(BencodeError):
        decode(data)




# encode

@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (42, b"i42e"),
        (0, b"i0e"),
        (-3, b"i-3e"),
        (b"spam", b"4:spam"),
        (b"", b"0:"),
        ("spam", b"4:spam"),             # str is encoded as UTF-8 bytes
        ("ą", b"2:\xc4\x85"),            # length counts bytes, not characters
        ([], b"le"),
        ([b"spam", 42], b"l4:spami42ee"),
        ([1, [2]], b"li1eli2eee"),       # nested list
        ({}, b"de"),
        ({b"cow": b"moo"}, b"d3:cow3:mooe"),
        ({"cow": "moo"}, b"d3:cow3:mooe"),  # str keys
    ],
)
def test_encode(value, expected):
    assert encode(value) == expected


def test_encode_sorts_dict_keys():
    assert encode({b"b": 1, b"a": 2}) == b"d1:ai2e1:bi1ee"


@pytest.mark.parametrize(
    "value",
    [
        3.14,           # float
        None,
        True,           # bool is not an int in bencode
        {1, 2},         # set
        {1: b"x"},      # integer as dict key
        [b"ok", None],  # invalid value inside a list
    ],
)
def test_encode_invalid_value(value):
    with pytest.raises(BencodeError):
        encode(value)


#round trip

@pytest.mark.parametrize(
    "value",
    [
        42,
        b"spam",
        [1, [2, [3]], b"x"],
        {b"info": {b"length": 5, b"name": b"file.bin", b"pieces": b"\x00\xff" * 10}},
    ],
)
def test_decode_encode_round_trip(value):
    assert decode(encode(value)) == value


def test_encode_decode_round_trip_keeps_bytes():
    data = b"d8:announce15:http://tracker/4:infod6:lengthi1024e4:name8:file.binee"
    assert encode(decode(data)) == data