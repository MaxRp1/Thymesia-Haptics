"""Rebuild an asset pair while preserving unaffected exports and dependency order."""

import struct
import zlib

from .binary import names, read_i32, write_i32
from .pak import build, i32, verify

table = []
for i in range(256):
    v = i << 24
    for j in range(8):
        v = ((v << 1) ^ (0x04C11DB7 if v >> 31 else 0)) & 0xFFFFFFFF
    table.append(v)


def hn(s):
    crc = 0
    for a in s.upper().encode("ascii"):
        crc = (crc >> 8) ^ table[(crc ^ a) & 255]
    return crc & 65535


def nameentry(s):
    return (
        i32(len(s) + 1)
        + s.encode("ascii")
        + bytes(1)
        + struct.pack("<HH", hn(s), zlib.crc32(s.encode("utf-32le")) & 65535)
    )


class Asset:
    def __init__(self, e):
        self.e = e
        (self.root,) = [k[:-6] for k in e if k.endswith(".uasset")]
        a = self.a = e[self.root + "uasset"]
        self.ns = list(names(a))
        self.im = []
        self.deps = {}
        self.blobs = {}
        self.original = {}
        c = e[self.root + "uexp"]
        assert (
            len(a) == read_i32(a, 189) + 4 * read_i32(a, 185)
            and read_i32(a, 169) == len(a) + len(c) - 4
        )
        for j in range(1, read_i32(a, 57) + 1):
            p = self.loc(j)
            start = read_i32(a, p + 36) - len(a)
            assert start == sum(map(len, self.blobs.values()))
            self.original[j] = self.blobs[j] = c[start : start + read_i32(a, p + 28)]
            first, *counts = struct.unpack_from("<5i", a, p + 84)
            self.deps[j] = []
            for size in counts:
                self.deps[j].append(
                    [
                        read_i32(a, read_i32(a, 189) + 4 * (first + k))
                        for k in range(size)
                    ]
                )
                first += size
        assert sum(map(len, self.blobs.values())) == len(c) - 4
        self.tail = c[-4:]

    def loc(self, j):
        return read_i32(self.a, 61) + 104 * (j - 1)

    def name(self, s):
        if s not in self.ns:
            self.ns.append(s)
        return i32(self.ns.index(s)) + i32(0)

    def imp(self, s, parent, kind="Function", package="/Script/CoreUObject"):
        self.im.append(
            self.name(package) + self.name(kind) + i32(parent) + self.name(s)
        )
        return -read_i32(self.a, 65) - len(self.im)

    def need(self, j, *refs):
        for x in refs:
            if not any(x in a for a in self.deps[j][:2]):
                self.deps[j][1].append(x)

    def finish(self):
        a = self.a
        h = bytearray(a)
        extra = b"".join(map(nameentry, self.ns[read_i32(a, 41) :]))
        im = b"".join(self.im)
        x = len(extra) + len(im)
        tail = bytearray()
        for j, groups in self.deps.items():
            p = self.loc(j)
            if any(groups):
                write_i32(h, p + 84, len(tail) // 4)
            for idx, g in enumerate(groups):
                write_i32(h, p + 88 + 4 * idx, len(g))
                tail += b"".join(map(i32, g))
        y = x + len(tail) - 4 * read_i32(a, 185)
        size = len(a) + y
        c = bytearray()
        for j, b in self.blobs.items():
            p = self.loc(j)
            write_i32(h, p + 36, size + len(c))
            write_i32(h, p + 28, len(b))
            c += b
        for k, val in [
            (24, size),
            (41, len(self.ns)),
            (61, read_i32(a, 61) + x),
            (65, read_i32(a, 65) + len(self.im)),
            (69, read_i32(a, 69) + len(extra)),
            (73, read_i32(a, 73) + x),
            (117, len(self.ns)),
            (165, read_i32(a, 165) + x),
            (169, size + len(c)),
            (185, len(tail) // 4),
            (189, read_i32(a, 189) + x),
        ]:
            write_i32(h, k, val)
        na = bytes(
            h[: read_i32(a, 69)]
            + extra
            + h[read_i32(a, 69) : read_i32(a, 61)]
            + im
            + h[read_i32(a, 61) : read_i32(a, 189)]
            + tail
        )
        assert len(na) == size and list(names(na)) == self.ns
        self.e[self.root + "uasset"] = na
        self.e[self.root + "uexp"] = bytes(c) + self.tail
        check = Asset(self.e)
        assert check.blobs == self.blobs and check.deps == self.deps
        data = build(self.e)
        verify(data, self.e)
        return data
