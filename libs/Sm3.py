

class SM3:
    MASK = 0xFFFFFFFF

    def __init__(self) -> None:
        self.IV = [
            1937774191, 1226093241, 388252375, 3666478592,
            2842636476, 372324522, 3817729613, 2969243214
        ]

        self.TJ = [0x79CC4519] * 16 + [0x7A879D8A] * 48

    def __rotate_left(self, a: int, k: int) -> int:
        k &= 31
        a &= self.MASK

        if k == 0:
            return a

        return (
            (a << k) | (a >> (32 - k))
        ) & self.MASK

    def __FFJ(self, X: int, Y: int, Z: int, j: int) -> int:
        if j < 16:
            return X ^ Y ^ Z

        return (X & Y) | (X & Z) | (Y & Z)

    def __GGJ(self, X: int, Y: int, Z: int, j: int) -> int:
        if j < 16:
            return X ^ Y ^ Z

        return (X & Y) | ((~X) & Z)

    def __P_0(self, X: int) -> int:
        return (
            X
            ^ self.__rotate_left(X, 9)
            ^ self.__rotate_left(X, 17)
        ) & self.MASK

    def __P_1(self, X: int) -> int:
        return (
            X
            ^ self.__rotate_left(X, 15)
            ^ self.__rotate_left(X, 23)
        ) & self.MASK

    def __CF(self, V_i: list, B_i: bytearray) -> list:
        W = [0] * 68

        for i in range(16):
            W[i] = int.from_bytes(
                B_i[i * 4:(i + 1) * 4],
                byteorder='big'
            )

        for j in range(16, 68):
            W[j] = self.__P_1(
                W[j - 16]
                ^ W[j - 9]
                ^ self.__rotate_left(W[j - 3], 15)
            ) ^ (
                self.__rotate_left(W[j - 13], 7)
            ) ^ W[j - 6]

            W[j] &= self.MASK

        W_1 = [
            W[j] ^ W[j + 4]
            for j in range(64)
        ]

        A, B, C, D, E, F, G, H = V_i

        for j in range(64):
            A12 = self.__rotate_left(A, 12)

            SS1 = self.__rotate_left(
                (A12 + E + self.__rotate_left(self.TJ[j], j))
                & self.MASK,
                7
            )

            SS2 = SS1 ^ A12

            TT1 = (
                self.__FFJ(A, B, C, j)
                + D + SS2 + W_1[j]
            ) & self.MASK

            TT2 = (
                self.__GGJ(E, F, G, j)
                + H + SS1 + W[j]
            ) & self.MASK

            D = C
            C = self.__rotate_left(B, 9)
            B = A
            A = TT1

            H = G
            G = self.__rotate_left(F, 19)
            F = E
            E = self.__P_0(TT2)

        return [
            (A ^ V_i[0]) & self.MASK,
            (B ^ V_i[1]) & self.MASK,
            (C ^ V_i[2]) & self.MASK,
            (D ^ V_i[3]) & self.MASK,
            (E ^ V_i[4]) & self.MASK,
            (F ^ V_i[5]) & self.MASK,
            (G ^ V_i[6]) & self.MASK,
            (H ^ V_i[7]) & self.MASK
        ]

    def sm3_hash(self, msg: bytes) -> bytes:
        if not isinstance(msg, (bytes, bytearray, memoryview)):
            raise TypeError("msg must be bytes-like")

        msg = bytearray(msg)
        len1 = len(msg)

        if len1 >= (1 << 61):
            raise ValueError("Message is too long")

        bit_length = len1 * 8

        msg.append(0x80)

        padding = (56 - len(msg) % 64) % 64
        msg.extend(b'\x00' * padding)

        msg.extend(bit_length.to_bytes(8, 'big'))

        V = self.IV.copy()

        for i in range(0, len(msg), 64):
            B = msg[i:i + 64]
            V = self.__CF(V, B)

        res = bytearray()

        for i in V:
            res.extend(i.to_bytes(4, 'big'))

        return bytes(res)
