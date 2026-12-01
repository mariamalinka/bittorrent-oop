from bittorrent_oop.errors import BencodeError

class _Decoder:
    def __init__(self, data: bytes) -> None:
        self._data = data
        self._pos = 0          

    def decode_value(self) -> object:
        char = self._data[self._pos:self._pos + 1]  

        if char ==b"i":
            return self._decode_int()
        elif char == char.isdigit():
            return self._decode_bytes()
        elif char==b"l":
            return self._decode_list()
        elif char==b"d":
            return self._decode_dict()
        else:
            raise BencodeError(f"Unexpected byte {char!r} at position {self._pos}")


        def _decode_int(self) -> int:
            self._pos += 1  # skip "i"

            try:
                end = self._data.index(b"e", self._pos)
            except ValueError:
                raise BencodeError("Integer is missing the closing 'e'") from None

            raw = self._data[self._pos:end]

            negative = raw.startswith(b"-")
            digits = raw[1:] if negative else raw

            if not digits.isdigit():
                raise BencodeError(f"Invalid integer: {raw!r}")
            if digits.startswith(b"0") and (len(digits) > 1 or negative):
                raise BencodeError(f"Invalid integer: {raw!r}")

            self._pos = end + 1  # move past "e"
            return int(raw)

        def _decode_bytes(self) -> bytes:
            try:
                colon = self._data.index(b":", self._pos)
            except ValueError:
                raise BencodeError("Byte string is missing ':'") from None

            raw_length = self._data[self._pos:colon]
            if not raw_length.isdigit():
                raise BencodeError(f"Invalid string length: {raw_length!r}")

            length = int(raw_length)
            start = colon + 1
            stop = start + length
            value = self._data[start:stop]

            if len(value) < length:
                raise BencodeError("Byte string is longer than the remaining data")

            self._pos = stop
            return value
