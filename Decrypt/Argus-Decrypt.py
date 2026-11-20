from base64 import b64decode
from hashlib import md5
from struct import unpack
from Crypto.Cipher.AES import new, MODE_CBC, block_size
from Crypto.Util.Padding import unpad
import json
from libs.Simon import simon_dec
from libs.Protobuf import ProtoBuf, ProtoFieldType


class ArgusDecoder:
    SIGN_KEY = (        b"\xac\x1a\xda\xae\x95\xa7\xaf\x94\xa5\x11J\xb3\xb3\xa9}\xd8"
b"\x00P\xaa\n91L@R\x8c\xae\xc9RV\xc2\x8c")
    SM3_OUTPUT = (       b"\xfcx\xe0\xa9ez\x0ct\x8c\xe5\x15Y\x90<\xcf\x03Q\x0eQ\xd3\xcf"
b"\xf22\xd7\x13C\xe8\x8a2\x1cS\x04")
    HEADER = b"\xa6n\xad\x9fw\x01\xd0\x0c\x18"
    SUFFIX = b"ao"
    PREFIX = b"\xf2\x81"
    BYTES_FIELDS = {10, 13, 14, 18, 19, 32}

    @staticmethod
    def _key_list() -> list:
        key = ArgusDecoder.SM3_OUTPUT[:32]
        key_list = []
        for _ in range(2):
            key_list += list(unpack("<QQ", key[_ * 16 : _ * 16 + 16]))
        return key_list

    @staticmethod
    def _decrypt_enc_pb(data: bytes) -> bytes:
        data = bytearray(data[::-1])
        l = len(data)
        xor_array = xor_array = data[:8]
        for i in range(8, l):
            data[i] ^= xor_array[i % 8]
        return bytes(data)

    @staticmethod
    def _simon_decrypt(enc_pb: bytes) -> bytes:
        key_list = ArgusDecoder._key_list()
        n = len(enc_pb)
        out = bytearray(n)
        for _ in range(n // 16):
            c0 = int.from_bytes(enc_pb[_ * 16 : _ * 16 + 8], "little")
            c1 = int.from_bytes(enc_pb[_ * 16 + 8 : _ * 16 + 16], "little")
            pt = simon_dec([c0, c1], key_list)
            out[_ * 16 : _ * 16 + 8] = pt[0].to_bytes(8, "little")
            out[_ * 16 + 8 : _ * 16 + 16] = pt[1].to_bytes(8, "little")
        return bytes(out)

    @staticmethod
    def decode(x_argus_b64: str) -> bytes:
        raw = b64decode(x_argus_b64)

        if not raw.startswith(ArgusDecoder.PREFIX):
            raise ValueError("x-argus prefix (\\xf2\\x81) bulunamadı")

        cipher_bytes = raw[len(ArgusDecoder.PREFIX):]
        key = md5(ArgusDecoder.SIGN_KEY[:16]).digest()
        iv = md5(ArgusDecoder.SIGN_KEY[16:]).digest()
        cipher = new(key, MODE_CBC, iv)
        decrypted = cipher.decrypt(cipher_bytes)
        try:
            decrypted = unpad(decrypted, block_size)
        except ValueError:
            pass
        if decrypted.startswith(ArgusDecoder.HEADER):
            decrypted = decrypted[len(ArgusDecoder.HEADER):]
        else:
            raise ValueError("header (a6 6e ad 9f 77 01 d0 0c 18) bulunamadı")

        if decrypted.endswith(ArgusDecoder.SUFFIX):
            decrypted = decrypted[: -len(ArgusDecoder.SUFFIX)]
        else:
            raise ValueError("suffix ('ao') bulunamadı")
        b_buffer = ArgusDecoder._decrypt_enc_pb(decrypted)
        b_buffer = b_buffer[8:]
        enc_pb = ArgusDecoder._simon_decrypt(b_buffer)
        try:
            enc_pb = unpad(enc_pb, block_size)
        except ValueError:
            pass
        return enc_pb

    @staticmethod
    def decode_to_dict(x_argus_b64: str) -> dict:
        pb_bytes = ArgusDecoder.decode(x_argus_b64)
        pb = ProtoBuf(pb_bytes)
        return ArgusDecoder._pb_to_dict(pb)

    @staticmethod
    def _pb_to_dict(pb: ProtoBuf) -> dict:
        result = {}
        idx_count = {}
        for f in pb.fields:
            idx_count[f.idx] = idx_count.get(f.idx, 0) + 1

        for f in pb.fields:
            v = ArgusDecoder._field_value(f)
            if idx_count[f.idx] > 1:
                result.setdefault(f.idx, []).append(v)
            else:
                result[f.idx] = v
        return result

    @staticmethod
    def _field_value(f):
        if f.type in (ProtoFieldType.INT32, ProtoFieldType.INT64, ProtoFieldType.VARINT):
            return f.val

        if f.type == ProtoFieldType.STRING:
            if f.idx in ArgusDecoder.BYTES_FIELDS:
                return f.val.hex()
            if f.isAsciiStr():
                return f.val.decode("utf-8")
            try:
                inner = ProtoBuf(f.val)
                if inner.fields:
                    return ArgusDecoder._pb_to_dict(inner)
            except Exception:
                pass
            return f.val.hex()
        return str(f)

if __name__ == "__main__":
    x_argus = "8oEzzYYQyj8eTZ27kE36t4leAIHdoIk7gpm/pA5oXyaDQO4DfJa4epaM75FBoQcLD0EmkIM/sdgLgd0CbTT35Tv6igMSBZKM8KWJtMdjxhVklMqw8VZbwhQz5TEGShBJWvLCZT6tQI4wADh2holFfuyDBd9ht9ptPWztPpQgO/f5KOyYJ/R5rgkYuigtk04hhpKZ/pWYdZ8/lxep+TpeUkO0MROxHeldhPTvSGQ4o0XI5GxrYfd10T0mwx0XJbtVK/J430BK613gvgePOH90ZcCNkJbQaShlRVzECAa7P8718Q=="

    pb_bytes = ArgusDecoder.decode(x_argus)
    print("protobuf_hex:", pb_bytes.hex(),"\n")
    d = ArgusDecoder.decode_to_dict(x_argus)
    print(json.dumps(d, indent=2, default=str))