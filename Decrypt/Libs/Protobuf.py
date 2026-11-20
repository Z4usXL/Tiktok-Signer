
from enum import IntEnum, unique
import ctypes


class ProtoError(Exception):
    def __init__(self, msg):
        self.msg = msg
        super().__init__(msg)

    def __str__(self):
        return repr(self.msg)


@unique
class ProtoFieldType(IntEnum):
    VARINT = 0
    INT64 = 1
    STRING = 2
    GROUPSTART = 3
    GROUPEND = 4
    INT32 = 5
    ERROR1 = 6
    ERROR2 = 7


class ByteBuf:
    def __init__(self, data, size=None):
        if data is not None:
            self.mem = data

        if size is not None:
            if size < 0:
                raise ValueError("Invalid buffer size")
            self.data_size = size
        elif data is not None:
            self.data_size = len(data)
        else:
            raise ValueError("Either size or data must be provided")

        if data is not None and self.data_size > len(data):
            raise ValueError("Size exceeds buffer length")

        self.pos = 0

    def data(self):
        return self.mem

    def size(self):
        return self.data_size

    def remove_padding(self):
        padding_size = pkcs7_padding_data_length(
            self.mem, self.data_size, 16
        )

        if padding_size == 0:
            return self.data_size

        self.data_size = padding_size
        self.mem = self.mem[:self.data_size]

        return self.mem


class ProtoField:
    def __init__(self, idx, type, val):
        self.idx = idx
        self.type = ProtoFieldType(type)
        self.val = val

    def isAsciiStr(self):
        if not isinstance(self.val, bytes):
            return False

        return all(0x20 <= b <= 0x7E for b in self.val)

    def __str__(self):
        if self.type in (
            ProtoFieldType.INT32,
            ProtoFieldType.INT64,
            ProtoFieldType.VARINT
        ):
            return '%d(%s): %d' % (
                self.idx, self.type.name, self.val
            )

        elif self.type == ProtoFieldType.STRING:
            if self.isAsciiStr():
                return '%d(%s): "%s"' % (
                    self.idx,
                    self.type.name,
                    self.val.decode('ascii')
                )

            return '%d(%s): h"%s"' % (
                self.idx,
                self.type.name,
                self.val.hex()
            )

        return '%d(%s): %s' % (
            self.idx, self.type.name, self.val
        )


class ProtoReader:
    def __init__(self, data):
        self.data = memoryview(data)
        self.pos = 0

    def seek(self, pos):
        if not 0 <= pos <= len(self.data):
            raise ProtoError("Invalid seek position")

        self.pos = pos

    def isRemain(self, length):
        return 0 <= length and self.pos + length <= len(self.data)

    def read0(self):
        if not self.isRemain(1):
            raise ProtoError("Unexpected end of protobuf data")

        ret = self.data[self.pos]
        self.pos += 1

        return ret & 0xFF

    def read(self, length):
        if not self.isRemain(length):
            raise ProtoError("Unexpected end of protobuf data")

        ret = self.data[self.pos:self.pos + length]
        self.pos += length

        return bytes(ret)

    def readInt32(self):
        return int.from_bytes(
            self.read(4),
            byteorder='little',
            signed=False
        )

    def readInt64(self):
        return int.from_bytes(
            self.read(8),
            byteorder='little',
            signed=False
        )

    def readVarint(self):
        vint = 0

        for n in range(10):
            byte = self.read0()

            vint |= (byte & 0x7F) << (7 * n)

            if byte < 0x80:
                return vint

        raise ProtoError("Varint is too long")

    def readString(self):
        length = self.readVarint()

        if length > len(self.data) - self.pos:
            raise ProtoError("Invalid string length")

        return self.read(length)


class ProtoWriter:
    def __init__(self):
        self.data = bytearray()

    def write0(self, byte):
        self.data.append(byte & 0xFF)

    def write(self, bytes):
        self.data.extend(bytes)

    def writeInt32(self, int32):
        if not 0 <= int32 <= 0xFFFFFFFF:
            raise ProtoError("Invalid INT32 value")

        self.write(
            int32.to_bytes(4, byteorder='little', signed=False)
        )

    def writeInt64(self, int64):
        if not 0 <= int64 <= 0xFFFFFFFFFFFFFFFF:
            raise ProtoError("Invalid INT64 value")

        self.write(
            int64.to_bytes(8, byteorder='little', signed=False)
        )

    def writeVarint(self, vint):
        if not isinstance(vint, int) or vint < 0:
            raise ProtoError("Invalid varint value")

        while vint >= 0x80:
            self.write0((vint & 0x7F) | 0x80)
            vint >>= 7

        self.write0(vint)

    def writeString(self, bytes):
        self.writeVarint(len(bytes))
        self.write(bytes)

    def toBytes(self):
        return bytes(self.data)


class ProtoBuf:
    def __init__(self, data=None):
        self.fields = []

        if data is not None:
            if not isinstance(data, (bytes, dict)):
                raise ProtoError(
                    'unsupport type(%s) to protobuf' % type(data)
                )

            if isinstance(data, bytes) and data:
                self.__parseBuf(data)

            elif isinstance(data, dict) and data:
                self.__parseDict(data)

    def __getitem__(self, idx):
        pf = self.get(int(idx))

        if pf is None:
            return None

        if pf.type != ProtoFieldType.STRING:
            return pf.val

        if not isinstance(idx, int):
            return pf.val

        if pf.val is None:
            return None

        if pf.isAsciiStr():
            return pf.val.decode('utf-8')

        return ProtoBuf(pf.val)

    def __parseBuf(self, bytes):
        reader = ProtoReader(bytes)

        while reader.isRemain(1):
            key = reader.readVarint()

            field_type = ProtoFieldType(key & 0x7)
            field_idx = key >> 3

            if field_idx == 0:
                raise ProtoError("Invalid field index")

            if field_type == ProtoFieldType.INT32:
                self.put(
                    ProtoField(
                        field_idx,
                        field_type,
                        reader.readInt32()
                    )
                )

            elif field_type == ProtoFieldType.INT64:
                self.put(
                    ProtoField(
                        field_idx,
                        field_type,
                        reader.readInt64()
                    )
                )

            elif field_type == ProtoFieldType.VARINT:
                self.put(
                    ProtoField(
                        field_idx,
                        field_type,
                        reader.readVarint()
                    )
                )

            elif field_type == ProtoFieldType.STRING:
                self.put(
                    ProtoField(
                        field_idx,
                        field_type,
                        reader.readString()
                    )
                )

            else:
                raise ProtoError(
                    'parse protobuf error, unexpected field type: %s'
                    % field_type.name
                )

    def toBuf(self):
        writer = ProtoWriter()

        for field in self.fields:
            key = (field.idx << 3) | (field.type & 7)

            writer.writeVarint(key)

            if field.type == ProtoFieldType.INT32:
                writer.writeInt32(field.val)

            elif field.type == ProtoFieldType.INT64:
                writer.writeInt64(field.val)

            elif field.type == ProtoFieldType.VARINT:
                writer.writeVarint(field.val)

            elif field.type == ProtoFieldType.STRING:
                writer.writeString(field.val)

            else:
                raise ProtoError(
                    'encode to protobuf error, unexpected field type: %s'
                    % field.type.name
                )

        return writer.toBytes()

    def dump(self):
        for field in self.fields:
            print(field)

    def getList(self, idx):
        return [
            field for field in self.fields
            if field.idx == idx
        ]

    def get(self, idx):
        for field in self.fields:
            if field.idx == idx:
                return field

        return None

    def getInt(self, idx):
        pf = self.get(idx)

        if pf is None:
            return 0

        if pf.type in (
            ProtoFieldType.INT32,
            ProtoFieldType.INT64,
            ProtoFieldType.VARINT
        ):
            return pf.val

        raise ProtoError("getInt(%d) -> %s" % (idx, pf.type))

    def getBytes(self, idx):
        pf = self.get(idx)

        if pf is None:
            return None

        if pf.type == ProtoFieldType.STRING:
            return pf.val

        raise ProtoError("getBytes(%d) -> %s" % (idx, pf.type))

    def getUtf8(self, idx):
        bs = self.getBytes(idx)

        if bs is None:
            return None

        try:
            return bs.decode('utf-8')
        except UnicodeDecodeError as e:
            raise ProtoError("Invalid UTF-8 data: %s" % e)

    def getProtoBuf(self, idx):
        bs = self.getBytes(idx)

        if bs is None:
            return None

        return ProtoBuf(bs)

    def put(self, field: ProtoField):
        if not isinstance(field, ProtoField):
            raise ProtoError("Invalid ProtoField")

        if field.idx <= 0:
            raise ProtoError("Invalid field index")

        self.fields.append(field)

    def putInt32(self, idx, int32):
        self.put(
            ProtoField(idx, ProtoFieldType.INT32, int32)
        )

    def putInt64(self, idx, int64):
        self.put(
            ProtoField(idx, ProtoFieldType.INT64, int64)
        )

    def putVarint(self, idx, vint):
        self.put(
            ProtoField(idx, ProtoFieldType.VARINT, vint)
        )

    def putBytes(self, idx, data):
        self.put(
            ProtoField(idx, ProtoFieldType.STRING, data)
        )

    def putUtf8(self, idx, data):
        self.put(
            ProtoField(
                idx,
                ProtoFieldType.STRING,
                data.encode('utf-8')
            )
        )

    def putProtoBuf(self, idx, data):
        self.put(
            ProtoField(
                idx,
                ProtoFieldType.STRING,
                data.toBuf()
            )
        )

    def __parseDict(self, data):
        for k, v in data.items():
            if isinstance(v, bool):
                self.putVarint(k, int(v))

            elif isinstance(v, int):
                self.putVarint(k, v)

            elif isinstance(v, str):
                self.putUtf8(k, v)

            elif isinstance(v, bytes):
                self.putBytes(k, v)

            elif isinstance(v, dict):
                self.putProtoBuf(k, ProtoBuf(v))

            elif isinstance(v, (list, tuple)):
                for item in v:
                    if isinstance(item, bool):
                        self.putVarint(k, int(item))

                    elif isinstance(item, int):
                        self.putVarint(k, item)

                    elif isinstance(item, str):
                        self.putUtf8(k, item)

                    elif isinstance(item, bytes):
                        self.putBytes(k, item)

                    elif isinstance(item, dict):
                        self.putProtoBuf(k, ProtoBuf(item))

                    else:
                        raise ProtoError(
                            'unsupport type(%s) in list to protobuf'
                            % type(item)
                        )

            else:
                raise ProtoError(
                    'unsupport type(%s) to protobuf' % type(v)
                )

    def toDict(self, out):
        for k, v in out.items():
            fields = self.getList(k)

            if not fields:
                out[k] = [] if isinstance(v, (list, tuple)) else None
                continue

            def convert(field, template):
                if isinstance(template, bool) or isinstance(template, int):
                    if field.type != ProtoFieldType.STRING:
                        return field.val
                    return field.val

                elif isinstance(template, str):
                    if field.type != ProtoFieldType.STRING:
                        return field.val
                    try:
                        return field.val.decode('utf-8')
                    except UnicodeDecodeError:
                        return field.val

                elif isinstance(template, bytes):
                    return field.val

                elif isinstance(template, dict):
                    if field.type != ProtoFieldType.STRING:
                        return field.val
                    return ProtoBuf(field.val).toDict(template.copy())

                return field.val

            if isinstance(v, (list, tuple)):
                out[k] = [
                    convert(field, v[0]) if v
                    else field.val
                    for field in fields
                ]

            else:
                out[k] = convert(fields[0], v)

        return out
