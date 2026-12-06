from bittorrent_oop.errors import BencodeError

class _Decoder:
    def __init__(self, data: bytes) -> None:
        self._data = data
        self._pos = 0          

    def decode_value(self) -> object:
        char = self._data[self._pos:self._pos + 1]  

        if char ==b"i":
            return self._decode_int()
        elif char.isdigit():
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


    def _decode_list(self)->list:
        self._pos+=1 #skip l
        items=[]
        while self._data[self._pos:self._pos + 1] != b"e":
            items.append(self.decode_value())
        self._pos+=1 #skip e
        return items

    def _decode_dict(self)->dict:
        self._pos+=1
        dct={}
        while self._data[self._pos:self._pos+1]!=b"e":
            key=self.decode_value()
            if not isinstance(key, bytes):
                        raise BencodeError(f"Dictionary key must be a byte string, got {key!r}")
            value=self.decode_value()
            dct[key]=value
        self._pos+=1
        return dct
            
def decode(data: bytes) -> object:
    #Decode bencoded bytes into Python objects
    decoder = _Decoder(data)
    value = decoder.decode_value()
    if decoder._pos != len(data):
        raise BencodeError("Trailing data after bencoded value")
    return value


def encode(value: object) -> bytes:
    #Encode a Python object as bencoded bytes
    if isinstance(value, bool):
        raise BencodeError("Booleans are not supported in bencode")
    elif isinstance(value, int):
        return f"i{value}e".encode()               # b"i" + int as bytes + b"e"
    elif isinstance(value, bytes):
        return f"{len(value)}:".encode()+value # len + b":" + bytes
    elif isinstance(value, str):
        return encode(value.encode("utf-8"))# as bytes
    elif isinstance(value, list):
          return b"l" + b"".join(encode(item) for item in value) + b"e"          # b"l" + encode(every el) + b"e"
    elif isinstance(value, dict):
        # b"d" + encode(key) + encode(value) + b"e"
        pairs = []
        for key, item in value.items():
            if isinstance(key, str):
                key = key.encode("utf-8")
            if not isinstance(key, bytes):
                raise BencodeError(f"Dictionary key must be bytes or str, got {key!r}")
            pairs.append((key, item))

        pairs.sort(key=lambda pair: pair[0])  
        return b"d" + b"".join(encode(k) + encode(v) for k, v in pairs) + b"e"
    else:
        raise BencodeError(f"Cannot encode value of type {type(value).__name__}")

