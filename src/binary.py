"""UE4 cooked object and field references. Offsets are edition specific."""

import hashlib
import struct

from .pak import Reader, extract, files


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read_i32(b, i):
    return struct.unpack_from("<i", b, i)[0]


def write_i32(b, i, v):
    struct.pack_into("<i", b, i, v)


def float32(v):
    return struct.pack("<f", v)


def names(b):
    a = Reader(b)
    a.seek(read_i32(b, 45))
    out = {}
    for _ in range(read_i32(b, 41)):
        pos = a.tell()
        s = a.st()
        a.read(4)
        out[s] = b[pos : a.tell()]
    assert a.tell() == read_i32(b, 69) and len(out) == read_i32(b, 41)
    return out


def byname(s):
    return extract(next(k for k in files if k.endswith("/" + s)))


def get(name):
    k = next(x for x in files if x.endswith("/" + name + ".uasset"))
    b = Reader(extract(k))
    c = extract(k[:-6] + "uexp")
    b.seek(41)
    nn = b.u()
    no = b.u()
    b.read(8)
    ne = b.u()
    eo = b.u()
    ni = b.u()
    io = b.u()
    end = b.u()
    b.seek(no)
    names = []
    for i in range(nn):
        names.append(b.st())
        b.read(4)

    def obj(x):
        return names[im[-1 - x][5]] if x < 0 else names[ex[x - 1][4]] if x else "-"

    b.seek(io)
    im = [struct.unpack("<7i", b.read(28)) for _ in range(ni)]
    b.seek(eo)
    ex = []
    for i in range(ne):
        b.seek(eo + i * ((end - eo) // ne))
        ex.append(struct.unpack("<7iqq", b.read(44)))
    return names, im, ex, c, obj
