import base64
import hashlib
import ctypes

def md5bytes(data: bytes) -> str:
    m = hashlib.md5()
    m.update(data)
    return m.hexdigest()

def validate(num):
    return num & 0xFFFFFFFFFFFFFFFF

def __ROR__(value, count: int) -> int:
    nbits = 64
    count %= nbits
    v = validate(value)
    return validate((v >> count) | (v << (nbits - count)))

def __ROL__(value, count: int) -> int:
    nbits = 64
    count %= nbits
    v = validate(value)
    return validate((v << count) | (v >> (nbits - count)))

def set_type_data(ptr, index, data, data_type):
    if data_type == "uint64_t":
        ptr[index * 8 : (index + 1) * 8] = data.to_bytes(8, "little")
    else:
        raise ValueError("Invalid data type")

def build_hash_table(md5hex: bytes) -> bytearray:
    hash_table = bytearray(272 + 16)
    hash_table[:32] = md5hex

    temp = []
    for i in range(4):
        temp.append(int.from_bytes(hash_table[i * 8 : (i + 1) * 8], byteorder="little"))

    buffer_b0 = temp[0]
    buffer_b8 = temp[1]
    temp.pop(0)
    temp.pop(0)

    for i in range(0x22):
        x9 = buffer_b0
        x8 = buffer_b8
        x8 = validate(__ROR__(x8, 8))
        x8 = validate(x8 + x9)
        x8 = validate(x8 ^ i)
        temp.append(x8)
        x8 = validate(x8 ^ __ROR__(x9, 61))
        set_type_data(hash_table, i + 1, x8, "uint64_t")
        buffer_b0 = x8
        buffer_b8 = temp[0]
        temp.pop(0)

    return hash_table

def decrypt_ladon_input(hash_table, input_data: bytes) -> bytes:
    data0 = int.from_bytes(input_data[:8], byteorder="little")
    data1 = int.from_bytes(input_data[8:], byteorder="little")

    for i in range(0x21, -1, -1):
        hash_val = int.from_bytes(hash_table[i * 8 : (i + 1) * 8], byteorder="little")
        data0_old = __ROL__(validate(data1 ^ data0), 61)
        tmp = validate(data1 ^ hash_val)
        tmp = validate(tmp - data0_old)
        data1_old = __ROL__(tmp, 8)
        data0 = data0_old
        data1 = data1_old

    out = bytearray(16)
    out[:8] = data0.to_bytes(8, byteorder="little")
    out[8:] = data1.to_bytes(8, byteorder="little")
    return bytes(out)

def pkcs7_unpad(buffer: bytearray) -> bytes:
    if not buffer:
        return bytes(buffer)
    pad = buffer[-1]
    if pad < 1 or pad > 16:
        return bytes(buffer)
    for b in buffer[-pad:]:
        if b != pad:
            return bytes(buffer)
    return bytes(buffer[:-pad])

def ladon_decrypt(encoded_str: str, aid: int = 1233) -> str:
    raw = base64.b64decode(encoded_str)

    if len(raw) < 20:
        raise ValueError("Geçersiz Ladon verisi (çok kısa)")

    random_bytes = raw[:4]
    ciphertext = raw[4:]

    if len(ciphertext) % 16 != 0:
        raise ValueError(
            f"Ciphertext uzunluğu 16'nın katı değil ({len(ciphertext)})."
        )

    keygen = random_bytes + str(aid).encode()
    md5hex = md5bytes(keygen)
    hash_table = build_hash_table(md5hex.encode())

    plain_padded = bytearray(len(ciphertext))
    for i in range(len(ciphertext) // 16):
        plain_padded[i*16:(i+1)*16] = decrypt_ladon_input(
            hash_table, ciphertext[i*16:(i+1)*16]
        )

    plaintext = pkcs7_unpad(plain_padded)
    return plaintext.decode(errors="replace")

if __name__ == "__main__":
    encoded_str = "9KhBhKdXOYRdMxMwsB5/n0s05O38m4U9uL9buoKC9aIZ8l/i"
    aid = 1233

    try:
        result = ladon_decrypt(encoded_str, aid)
        d_khronos, d_lc_id, d_aid = result.split("-")
        print(f"  khronos = {d_khronos}")
        print(f"  licance_id   = {d_lc_id}")
        print(f"  aid     = {d_aid}")
    except Exception as e:
        print(f"HATA: {e}")