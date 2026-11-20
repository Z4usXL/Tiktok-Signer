
from ctypes import c_ulonglong

MASK = 0xFFFFFFFFFFFFFFFF
ROUNDS = 72


def get_bit(val, pos):
    return (val >> pos) & 1


def rotate_left(v, n):
    n %= 64
    v &= MASK

    if n == 0:
        return v

    return ((v << n) | (v >> (64 - n))) & MASK


def rotate_right(v, n):
    n %= 64
    v &= MASK

    if n == 0:
        return v

    return ((v >> n) | (v << (64 - n))) & MASK


def key_expansion(key):
    if len(key) < 4:
        raise ValueError("Key must contain at least 4 words")

    key = list(key[:ROUNDS])

    key.extend([0] * (ROUNDS - len(key)))

    for i in range(4, ROUNDS):
        tmp = rotate_right(key[i - 1], 3)
        tmp ^= key[i - 3]
        tmp ^= rotate_right(tmp, 1)

        key[i] = (
            (~key[i - 4] & MASK)
            ^ tmp
            ^ get_bit(0x3DC94C3A046D678B, (i - 4) % 62)
            ^ 3
        ) & MASK

    return key


def simon_dec(ct, k, c=0):
    if len(ct) != 2:
        raise ValueError("Ciphertext must contain 2 words")

    if len(k) != 4:
        raise ValueError("Key must contain 4 words")

    if c not in (0, 1):
        raise ValueError("Invalid c value")

    key = key_expansion(k)

    x_i = ct[0] & MASK
    x_i1 = ct[1] & MASK

    if c == 1:
        for i in range(ROUNDS - 1, -1, -1):
            tmp = x_i

            f = rotate_left(x_i, 1)

            x_i = (
                x_i1
                ^ f
                ^ rotate_left(x_i, 2)
                ^ key[i]
            ) & MASK

            x_i1 = tmp

    else:
        for i in range(ROUNDS - 1, -1, -1):
            tmp = x_i

            f = (
                rotate_left(x_i, 1)
                & rotate_left(x_i, 8)
            )

            x_i = (
                x_i1
                ^ f
                ^ rotate_left(x_i, 2)
                ^ key[i]
            ) & MASK

            x_i1 = tmp

    return [x_i, x_i1]


def simon_enc(pt, k, c=0):
    if len(pt) != 2:
        raise ValueError("Plaintext must contain 2 words")

    if len(k) != 4:
        raise ValueError("Key must contain 4 words")

    if c not in (0, 1):
        raise ValueError("Invalid c value")

    key = key_expansion(k)

    x_i = pt[0] & MASK
    x_i1 = pt[1] & MASK

    if c == 1:
        for i in range(ROUNDS):
            tmp = x_i1

            f = rotate_left(x_i1, 1)

            x_i1 = (
                x_i
                ^ f
                ^ rotate_left(x_i1, 2)
                ^ key[i]
            ) & MASK

            x_i = tmp

    else:
        for i in range(ROUNDS):
            tmp = x_i1

            f = (
                rotate_left(x_i1, 1)
                & rotate_left(x_i1, 8)
            )

            x_i1 = (
                x_i
                ^ f
                ^ rotate_left(x_i1, 2)
                ^ key[i]
            ) & MASK

            x_i = tmp

    return [x_i, x_i1]
